#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script to reprocess existing analysis results and add organization grouping
"""

import json
from ollama_analyzer import OllamaAnalyzer

def reprocess_analysis_results(input_file: str = "analysis_results.json", output_file: str = "analysis_results_grouped.json"):
    """Reprocess existing analysis results to add organization grouping"""
    
    # Initialize analyzer for organization grouping
    analyzer = OllamaAnalyzer()
    
    # Load existing results
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            results = json.load(f)
    except FileNotFoundError:
        print(f"File {input_file} not found!")
        return
    
    print(f"Loaded {len(results)} documents from {input_file}")
    
    # Process each result to add organization grouping
    for i, result in enumerate(results):
        print(f"Processing document {i+1}/{len(results)}: {result['filename']} - Page {result['page']}")
        
        entities = result.get('entities', {})
        organizations = entities.get('organizations', [])
        
        if organizations:
            # Group organizations
            grouped_orgs = analyzer.group_organizations(organizations)
            entities['grouped_organizations'] = grouped_orgs
            result['entities'] = entities
    
    # Save updated results
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"Updated results saved to {output_file}")
    
    # Print summary of grouped organizations
    print_organization_summary(results)

def print_organization_summary(results):
    """Print a summary of grouped organizations"""
    print("\n" + "="*80)
    print("ORGANIZATION GROUPING SUMMARY")
    print("="*80)
    
    all_grouped_orgs = {}
    all_orgs = set()
    
    for result in results:
        entities = result.get('entities', {})
        all_orgs.update(entities.get('organizations', []))
        
        # Collect grouped organizations
        if 'grouped_organizations' in entities:
            for canonical, variants in entities['grouped_organizations'].items():
                if canonical not in all_grouped_orgs:
                    all_grouped_orgs[canonical] = set()
                all_grouped_orgs[canonical].update(variants)
    
    print(f"Total unique organizations found: {len(all_orgs)}")
    print(f"Grouped into {len(all_grouped_orgs)} categories")
    
    print(f"\n" + "="*60)
    print("GROUPED ORGANIZATIONS")
    print("="*60)
    
    for canonical, variants in sorted(all_grouped_orgs.items()):
        if len(variants) > 1:  # Only show groups with multiple variants
            print(f"\n{canonical} ({len(variants)} variants):")
            for variant in sorted(variants):
                print(f"  - {variant}")
    
    print(f"\n" + "="*60)
    print("UNGROUPED ORGANIZATIONS")
    print("="*60)
    
    # Find organizations that weren't grouped
    grouped_variants = set()
    for variants in all_grouped_orgs.values():
        grouped_variants.update(variants)
    
    ungrouped = all_orgs - grouped_variants
    if ungrouped:
        for org in sorted(ungrouped):
            print(f"  - {org}")
    else:
        print("All organizations were successfully grouped!")

if __name__ == "__main__":
    reprocess_analysis_results()