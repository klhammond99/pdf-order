#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module Description: Ollama-based text analysis for keyword extraction
Author: Kevin Hammond
Date: 2025-June
"""

import requests
import json
import re
from typing import List, Dict, Any
from datetime import datetime
import os
from convert_source import convert_from_pdf, make_dirs


class OllamaAnalyzer:
    def __init__(self, model_name: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model_name = model_name
        self.base_url = base_url
        self.api_url = f"{base_url}/api/generate"
    
    def test_connection(self) -> bool:
        """Test if Ollama is running and accessible"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
    
    def generate_response(self, prompt: str, stream: bool = False, delay: float = 1.0) -> str:
        """Send a prompt to Ollama and get response with rate limiting"""
        import time
        
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": stream
        }
        
        try:
            # Add delay to avoid rate limits
            time.sleep(delay)
            
            response = requests.post(self.api_url, json=payload, timeout=120)
            response.raise_for_status()
            
            if stream:
                # Handle streaming response
                full_response = ""
                for line in response.iter_lines():
                    if line:
                        data = json.loads(line.decode('utf-8'))
                        if 'response' in data:
                            full_response += data['response']
                        if data.get('done', False):
                            break
                return full_response
            else:
                # Handle non-streaming response
                return response.json()['response']
                
        except requests.exceptions.RequestException as e:
            if "rate limit" in str(e).lower() or "429" in str(e):
                print(f"Rate limit exceeded for model '{self.model_name}' on Ollama server at {self.base_url}: {e}")
            else:
                print(f"Error communicating with Ollama model '{self.model_name}' at {self.base_url}: {e}")
            return ""
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extract named entities with focus on organizations and categorization"""
        prompt = f"""
Analyze the following text and extract key information. Focus especially on identifying ALL organization names and categorizing them properly.

Return the results in JSON format with these categories:
- "names": List of person names found (only include if clearly important)
- "dates": List of dates found (in various formats)
- "organizations": List of ALL company/organization names (be comprehensive)
- "organization_categories": Object categorizing organizations by type (e.g., {{"healthcare": ["Hospital A", "Clinic B"], "financial": ["Bank C"], "government": ["Agency D"], "service": ["Company E"], "utility": ["Provider F"], "education": ["School G"]}})
- "locations": List of places/addresses
- "amounts": List of monetary amounts or quantities
- "keywords": List of important keywords or topics

Organization Categories to use:
- "healthcare": Medical facilities, hospitals, clinics, medical groups, healthcare providers
- "financial": Banks, credit unions, investment firms, insurance companies, financial advisors
- "government": Federal, state, local government agencies, departments, bureaus
- "service": Service providers, contractors, professional services, consulting firms
- "utility": Utility companies, telecommunications, internet providers, energy companies
- "education": Schools, universities, educational institutions, training centers
- "retail": Stores, restaurants, retail chains, e-commerce companies
- "other": Organizations that don't fit the above categories

Text to analyze:
{text}

Please return only valid JSON format without any additional text or explanation.
"""
        
        response = self.generate_response(prompt)
        
        # Try to parse JSON response
        try:
            # Clean up the response - sometimes models add extra text
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end != -1:
                json_str = response[json_start:json_end]
                return json.loads(json_str)
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error parsing JSON response: {e}")
            print(f"Raw response: {response}")
        
        # Fallback: return empty structure
        return {
            "names": [],
            "dates": [],
            "organizations": [],
            "organization_categories": {
                "healthcare": [],
                "financial": [],
                "government": [],
                "service": [],
                "utility": [],
                "education": [],
                "retail": [],
                "other": []
            },
            "locations": [],
            "amounts": [],
            "keywords": []
        }
    
    def normalize_organization_name(self, org_name: str) -> str:
        """Use AI to normalize and standardize organization names"""
        if not org_name:
            return ""
        
        # Clean up the input
        cleaned_name = org_name.strip()
        
        # Use AI to normalize the organization name
        prompt = f"""
Analyze this organization name and provide a standardized, canonical version: "{cleaned_name}"

Rules for normalization:
1. Expand common abbreviations (e.g., "Corp" -> "Corporation", "Inc" -> "Incorporated")
2. Standardize formatting and capitalization
3. Remove unnecessary punctuation or formatting artifacts
4. Keep the essential identifying information
5. If it's a department or division of a larger organization, include both (e.g., "XYZ Hospital - Cardiology Department")

Return only the normalized organization name, nothing else.
"""
        
        normalized = self.generate_response(prompt, delay=0.5).strip()
        
        # Fallback to cleaned original if AI response is empty or too different
        if not normalized or len(normalized) > len(cleaned_name) * 2:
            return cleaned_name
        
        return normalized
    
    def group_organizations(self, organizations: List[str]) -> Dict[str, List[str]]:
        """Group similar organization names together"""
        grouped = {}
        
        for org in organizations:
            if not org:
                continue
                
            normalized = self.normalize_organization_name(org)
            
            if normalized not in grouped:
                grouped[normalized] = []
            
            if org not in grouped[normalized]:
                grouped[normalized].append(org)
        
        return grouped
    
    def search_keywords(self, text: str, keywords: List[str]) -> Dict[str, List[str]]:
        """Search for specific keywords in text and return context"""
        results = {}
        
        for keyword in keywords:
            matches = []
            # Case-insensitive search with context
            pattern = re.compile(rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}', re.IGNORECASE)
            for match in pattern.finditer(text):
                matches.append(match.group().strip())
            results[keyword] = matches
        
        return results
    
    def summarize_document(self, text: str) -> str:
        """Generate a summary of the document"""
        prompt = f"""
Please provide a concise summary of the following document, highlighting the main points, key dates, people involved, and any important information:

{text}

Summary:
"""
        return self.generate_response(prompt)
    
    def classify_document(self, text: str) -> str:
        """Classify the type of document"""
        prompt = f"""
Analyze the following text and classify what type of document this is. Choose from these categories:
- Invoice
- Receipt  
- Letter/Correspondence
- Report
- Contract/Agreement
- Medical Record
- Legal Document
- Financial Statement
- Other

Text:
{text}

Document Type:
"""
        return self.generate_response(prompt).strip()


class DocumentProcessor:
    def __init__(self, analyzer: OllamaAnalyzer):
        self.analyzer = analyzer
        self.results = []
    
    def process_pdf_folder(self, source_folder: str = "source") -> List[Dict[str, Any]]:
        """Process all PDFs in the source folder"""
        if not os.path.exists(source_folder):
            print(f"Source folder '{source_folder}' not found!")
            return []
        
        # Use existing convert_from_pdf function
        all_pages = []
        for filename in os.listdir(source_folder):
            if filename.endswith(".pdf"):
                print(f"\nProcessing PDF: {filename}")
                pages = convert_from_pdf(source_folder, filename)
                all_pages.extend(pages)
        
        # Analyze each page with Ollama
        for page_data in all_pages:
            print(f"\nAnalyzing {page_data['filename']} - Page {page_data['page']}")
            
            # Extract entities
            entities = self.analyzer.extract_entities(page_data['text'])
            
            # Group organizations
            if entities.get('organizations'):
                grouped_orgs = self.analyzer.group_organizations(entities['organizations'])
                entities['grouped_organizations'] = grouped_orgs
            
            # Classify document
            doc_type = self.analyzer.classify_document(page_data['text'])
            
            # Create comprehensive result
            result = {
                'filename': page_data['filename'],
                'page': page_data['page'],
                'image_path': page_data['image_path'],
                'document_type': doc_type,
                'entities': entities,
                'text_preview': page_data['text'][:200] + "..." if len(page_data['text']) > 200 else page_data['text'],
                'full_text': page_data['text']
            }
            
            self.results.append(result)
        
        return self.results
    
    def search_all_documents(self, keywords: List[str]) -> Dict[str, List[Dict]]:
        """Search for keywords across all processed documents"""
        search_results = {}
        
        for keyword in keywords:
            search_results[keyword] = []
            
            for doc in self.results:
                matches = self.analyzer.search_keywords(doc['full_text'], [keyword])
                if matches[keyword]:  # If keyword found
                    search_results[keyword].append({
                        'filename': doc['filename'],
                        'page': doc['page'],
                        'matches': matches[keyword],
                        'document_type': doc['document_type']
                    })
        
        return search_results
    
    def save_results(self, output_file: str = "analysis_results.json"):
        """Save analysis results to JSON file"""
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"Results saved to {output_file}")
    
    def print_summary(self):
        """Print a summary of all analyzed documents with focus on organizations"""
        print("\n" + "="*80)
        print("DOCUMENT ANALYSIS SUMMARY")
        print("="*80)
        
        # Group by document type
        doc_types = {}
        all_names = set()
        all_dates = set()
        all_orgs = set()
        all_grouped_orgs = {}
        
        for result in self.results:
            doc_type = result['document_type']
            if doc_type not in doc_types:
                doc_types[doc_type] = 0
            doc_types[doc_type] += 1
            
            # Collect all entities
            entities = result['entities']
            all_names.update(entities.get('names', []))
            all_dates.update(entities.get('dates', []))
            all_orgs.update(entities.get('organizations', []))
            
            # Collect grouped organizations
            if 'grouped_organizations' in entities:
                for canonical, variants in entities['grouped_organizations'].items():
                    if canonical not in all_grouped_orgs:
                        all_grouped_orgs[canonical] = set()
                    all_grouped_orgs[canonical].update(variants)
        
        print(f"Total documents processed: {len(self.results)}")
        print(f"Document types found:")
        for doc_type, count in doc_types.items():
            print(f"  - {doc_type}: {count}")
        
        print(f"\n" + "="*60)
        print("ORGANIZATION ANALYSIS (By Category)")
        print("="*60)
        
        # Collect all organization categories
        all_org_categories = {
            "healthcare": set(),
            "financial": set(),
            "government": set(),
            "service": set(),
            "utility": set(),
            "education": set(),
            "retail": set(),
            "other": set()
        }
        
        for result in self.results:
            entities = result['entities']
            if 'organization_categories' in entities:
                for category, orgs in entities['organization_categories'].items():
                    if category in all_org_categories:
                        all_org_categories[category].update(orgs)
        
        # Display categorized organizations
        for category, orgs in all_org_categories.items():
            if orgs:
                print(f"\n{category.upper()}:")
                for org in sorted(orgs):
                    print(f"  - {org}")
        
        # Also show grouped organizations if available
        if all_grouped_orgs:
            print(f"\n" + "="*60)
            print("NORMALIZED ORGANIZATION NAMES")
            print("="*60)
            for canonical, variants in sorted(all_grouped_orgs.items()):
                print(f"\n{canonical}:")
                for variant in sorted(variants):
                    print(f"  - {variant}")
        
        print(f"\n" + "="*60)
        print("ALL UNIQUE ORGANIZATIONS")
        print("="*60)
        if all_orgs:
            for org in sorted(all_orgs):
                print(f"  - {org}")
        else:
            print("No organizations found")
        
        print(f"\nKey people mentioned: {', '.join(sorted(all_names)[:10]) if all_names else 'None'}")
        if len(all_names) > 10:
            print(f"  ... and {len(all_names) - 10} more")


def main():
    # Initialize analyzer
    analyzer = OllamaAnalyzer()
    
    # Test connection
    if not analyzer.test_connection():
        print("Error: Cannot connect to Ollama. Make sure it's running with 'brew services start ollama'")
        return
    
    print("Connected to Ollama successfully!")
    
    # Create processor
    processor = DocumentProcessor(analyzer)
    
    # Process all PDFs
    results = processor.process_pdf_folder("source")
    
    if not results:
        print("No documents processed. Make sure you have PDF files in the 'source' folder.")
        return
    
    # Save results
    processor.save_results()
    
    # Print summary
    processor.print_summary()
    
    # Example: Search for specific keywords
    search_keywords = ["john", "smith", "invoice", "2024", "payment"]
    print(f"\n" + "="*80)
    print("KEYWORD SEARCH RESULTS")
    print("="*80)
    
    search_results = processor.search_all_documents(search_keywords)
    for keyword, matches in search_results.items():
        print(f"\nKeyword: '{keyword}'")
        if matches:
            for match in matches:
                print(f"  Found in: {match['filename']} (Page {match['page']}) - {match['document_type']}")
                for context in match['matches'][:2]:  # Show first 2 matches
                    print(f"    Context: {context}")
        else:
            print("  No matches found")


if __name__ == "__main__":
    main()