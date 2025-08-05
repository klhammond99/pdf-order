#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script to organize document pages by organization and date, creating separate PDFs
"""

import json
import os
from datetime import datetime
from collections import defaultdict
import re
from PIL import Image
import img2pdf
from ollama_analyzer import OllamaAnalyzer

def parse_date(date_str):
    """Parse various date formats and return a datetime object for sorting"""
    if not date_str:
        return datetime.min
    
    # Common date patterns
    date_patterns = [
        r'(\d{1,2})/(\d{1,2})/(\d{4})',  # MM/DD/YYYY or M/D/YYYY
        r'(\d{1,2})-(\d{1,2})-(\d{4})',  # MM-DD-YYYY
        r'(\d{4})-(\d{1,2})-(\d{1,2})',  # YYYY-MM-DD
        r'(\d{1,2})/(\d{1,2})/(\d{2})',  # MM/DD/YY
        r'(\d{2})/(\d{2})/(\d{4})',      # MM/DD/YYYY
        r'(\d{4})',                      # Just year
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, str(date_str))
        if match:
            try:
                groups = match.groups()
                if len(groups) == 3:
                    if len(groups[0]) == 4:  # YYYY-MM-DD format
                        year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
                    else:  # MM/DD/YYYY format
                        month, day, year = int(groups[0]), int(groups[1]), int(groups[2])
                        if year < 100:  # Handle 2-digit years
                            year += 2000 if year < 50 else 1900
                elif len(groups) == 1:  # Just year
                    year, month, day = int(groups[0]), 1, 1
                
                return datetime(year, month, day)
            except (ValueError, IndexError):
                continue
    
    return datetime.min

def get_primary_organization(page_data, analyzer):
    """Determine the primary organization for a page"""
    entities = page_data.get('entities', {})
    organizations = entities.get('organizations', [])
    
    if not organizations:
        return "Unknown"
    
    # If we have grouped organizations, use the canonical name
    if 'grouped_organizations' in entities:
        grouped = entities['grouped_organizations']
        # Find the group with the most variants (likely the primary org)
        primary_group = max(grouped.items(), key=lambda x: len(x[1]), default=(None, []))
        if primary_group[0]:
            return primary_group[0]
    
    # Fallback: use the first organization or try to normalize it
    primary_org = organizations[0]
    return analyzer.normalize_organization_name(primary_org)

def get_earliest_date(page_data):
    """Get the earliest date from a page"""
    entities = page_data.get('entities', {})
    dates = entities.get('dates', [])
    
    if not dates:
        return datetime.min
    
    # Parse all dates and return the earliest
    parsed_dates = []
    for date_str in dates:
        parsed_date = parse_date(date_str)
        if parsed_date != datetime.min:
            parsed_dates.append(parsed_date)
    
    return min(parsed_dates) if parsed_dates else datetime.min

def group_by_date_and_type(pages):
    """Group pages by date and document type to combine receipts with invoices"""
    date_groups = defaultdict(list)
    
    # Group by date first
    for page in pages:
        date_key = page['date_str']
        date_groups[date_key].append(page)
    
    # Within each date, try to group receipts with invoices
    final_groups = []
    for date_key, date_pages in date_groups.items():
        # Separate by document type
        invoices = [p for p in date_pages if 'invoice' in p['document_type'].lower()]
        receipts = [p for p in date_pages if 'receipt' in p['document_type'].lower()]
        others = [p for p in date_pages if 'invoice' not in p['document_type'].lower() and 'receipt' not in p['document_type'].lower()]
        
        # If we have both invoices and receipts on the same date, group them together
        if invoices and receipts:
            combined_group = invoices + receipts
            combined_group.sort(key=lambda x: (x['filename'], x['page']))
            final_groups.append({
                'date': date_key,
                'type': 'Invoice+Receipt',
                'pages': combined_group
            })
        else:
            # Keep them separate if no matching pairs
            if invoices:
                final_groups.append({
                    'date': date_key,
                    'type': 'Invoice',
                    'pages': invoices
                })
            if receipts:
                final_groups.append({
                    'date': date_key,
                    'type': 'Receipt',
                    'pages': receipts
                })
        
        # Add other document types
        if others:
            final_groups.append({
                'date': date_key,
                'type': 'Other',
                'pages': others
            })
    
    return final_groups

def organize_documents_by_organization(input_file="analysis_results_grouped.json"):
    """Organize documents by organization and create separate PDFs"""
    
    # Load analysis results
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            results = json.load(f)
    except FileNotFoundError:
        print(f"File {input_file} not found!")
        return
    
    analyzer = OllamaAnalyzer()
    
    # Group pages by organization
    org_pages = defaultdict(list)
    
    print("Analyzing pages and grouping by organization...")
    
    for page_data in results:
        # Get primary organization
        primary_org = get_primary_organization(page_data, analyzer)
        
        # Get earliest date
        earliest_date = get_earliest_date(page_data)
        
        # Add page info
        page_info = {
            'filename': page_data['filename'],
            'page': page_data['page'],
            'image_path': page_data['image_path'],
            'date': earliest_date,
            'date_str': earliest_date.strftime('%Y-%m-%d') if earliest_date != datetime.min else 'No Date',
            'organizations': page_data.get('entities', {}).get('organizations', []),
            'document_type': page_data.get('document_type', 'Unknown')
        }
        
        org_pages[primary_org].append(page_info)
        print(f"  {page_data['filename']} Page {page_data['page']} -> {primary_org} ({page_info['date_str']}) [{page_info['document_type']}]")
    
    # Sort pages within each organization by date and group receipts with invoices
    for org in org_pages:
        org_pages[org].sort(key=lambda x: x['date'])
        # Group by date and document type
        grouped = group_by_date_and_type(org_pages[org])
        org_pages[org] = grouped
    
    # Create output directory
    output_dir = "organized_by_organization"
    os.makedirs(output_dir, exist_ok=True)
    
    # Create PDFs for each organization
    print(f"\nCreating PDFs for {len(org_pages)} organizations...")
    
    for org_name, date_groups in org_pages.items():
        total_pages = sum(len(group['pages']) for group in date_groups)
        print(f"\nProcessing {org_name} ({total_pages} pages in {len(date_groups)} date groups):")
        
        # Clean organization name for filename
        safe_org_name = re.sub(r'[^\w\s-]', '', org_name).strip()
        safe_org_name = re.sub(r'[-\s]+', '_', safe_org_name)
        
        # Collect all image paths from all date groups
        all_image_paths = []
        all_pages_info = []
        
        for group in date_groups:
            print(f"  Date: {group['date']} ({group['type']}) - {len(group['pages'])} pages")
            for page in group['pages']:
                image_path = page['image_path']
                if os.path.exists(image_path):
                    all_image_paths.append(image_path)
                    all_pages_info.append(page)
                    print(f"    {page['filename']} Page {page['page']} ({page['document_type']})")
                else:
                    print(f"    WARNING: Image not found: {image_path}")
        
        if all_image_paths:
            # Create PDF
            pdf_filename = f"{output_dir}/{safe_org_name}_chronological.pdf"
            
            try:
                # Convert images to PDF
                with open(pdf_filename, "wb") as f:
                    f.write(img2pdf.convert(all_image_paths))
                
                print(f"  ✓ Created: {pdf_filename}")
                
                # Create a summary file
                summary_filename = f"{output_dir}/{safe_org_name}_summary.txt"
                with open(summary_filename, 'w', encoding='utf-8') as f:
                    f.write(f"Organization: {org_name}\n")
                    f.write(f"Total Pages: {len(all_pages_info)}\n")
                    f.write(f"Date Groups: {len(date_groups)}\n")
                    if all_pages_info:
                        f.write(f"Date Range: {date_groups[0]['date']} to {date_groups[-1]['date']}\n\n")
                    
                    f.write("Document Groups (chronological order):\n")
                    f.write("-" * 50 + "\n")
                    
                    page_counter = 1
                    for group in date_groups:
                        f.write(f"\n{group['date']} - {group['type']} ({len(group['pages'])} pages):\n")
                        for page in group['pages']:
                            f.write(f"{page_counter:2d}. {page['filename']} Page {page['page']}\n")
                            f.write(f"    Type: {page['document_type']}\n")
                            if page['organizations']:
                                f.write(f"    Organizations: {', '.join(page['organizations'])}\n")
                            f.write("\n")
                            page_counter += 1
                
                print(f"  ✓ Created: {summary_filename}")
                
            except Exception as e:
                print(f"  ✗ Error creating PDF: {e}")
        else:
            print(f"  ✗ No valid images found for {org_name}")
    
    # Create overall summary
    summary_file = f"{output_dir}/organization_summary.txt"
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write("DOCUMENT ORGANIZATION SUMMARY\n")
        f.write("=" * 50 + "\n\n")
        
        total_pages = sum(sum(len(group['pages']) for group in date_groups) for date_groups in org_pages.values())
        total_groups = sum(len(date_groups) for date_groups in org_pages.values())
        f.write(f"Total Organizations: {len(org_pages)}\n")
        f.write(f"Total Pages: {total_pages}\n")
        f.write(f"Total Date Groups: {total_groups}\n\n")
        
        f.write("Organizations by Page Count:\n")
        f.write("-" * 30 + "\n")
        
        # Sort organizations by page count
        org_page_counts = []
        for org_name, date_groups in org_pages.items():
            page_count = sum(len(group['pages']) for group in date_groups)
            first_date = date_groups[0]['date'] if date_groups else 'No Date'
            last_date = date_groups[-1]['date'] if date_groups else 'No Date'
            org_page_counts.append((org_name, page_count, first_date, last_date, len(date_groups)))
        
        sorted_orgs = sorted(org_page_counts, key=lambda x: x[1], reverse=True)
        
        for org_name, page_count, first_date, last_date, group_count in sorted_orgs:
            date_range = f"{first_date} to {last_date}" if first_date != last_date else first_date
            f.write(f"{org_name}: {page_count} pages in {group_count} groups ({date_range})\n")
    
    print(f"\n✓ Organization summary created: {summary_file}")
    print(f"\n🎉 All documents organized! Check the '{output_dir}' folder for:")
    print("  - Individual PDFs for each organization (chronologically sorted)")
    print("  - Summary files for each organization")
    print("  - Overall organization summary")

if __name__ == "__main__":
    organize_documents_by_organization()