#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web interface for PDF analysis results
Author: Kevin Hammond
Date: 2025-June
"""

from flask import Flask, render_template, request, jsonify
import json
import os
from ollama_analyzer import OllamaAnalyzer, DocumentProcessor

app = Flask(__name__)

# Global variables to store analysis results
analysis_results = []
analyzer = None

def load_results():
    """Load analysis results from JSON file"""
    global analysis_results
    if os.path.exists("analysis_results.json"):
        with open("analysis_results.json", 'r', encoding='utf-8') as f:
            analysis_results = json.load(f)
    return analysis_results

@app.route('/')
def index():
    """Main dashboard"""
    results = load_results()
    
    # Aggregate statistics
    total_docs = len(results)
    doc_types = {}
    all_names = set()
    all_dates = set()
    all_orgs = set()
    
    for result in results:
        doc_type = result.get('document_type', 'Unknown')
        doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
        
        entities = result.get('entities', {})
        all_names.update(entities.get('names', []))
        all_dates.update(entities.get('dates', []))
        all_orgs.update(entities.get('organizations', []))
    
    stats = {
        'total_docs': total_docs,
        'doc_types': doc_types,
        'total_names': len(all_names),
        'total_dates': len(all_dates),
        'total_orgs': len(all_orgs),
        'all_names': sorted(list(all_names)),
        'all_dates': sorted(list(all_dates)),
        'all_orgs': sorted(list(all_orgs))
    }
    
    return render_template('index.html', results=results, stats=stats)

@app.route('/search')
def search():
    """Search interface"""
    return render_template('search.html')

@app.route('/api/search', methods=['POST'])
def api_search():
    """API endpoint for searching documents"""
    global analyzer
    
    if not analyzer:
        analyzer = OllamaAnalyzer()
    
    data = request.get_json()
    keywords = data.get('keywords', [])
    
    if not keywords:
        return jsonify({'error': 'No keywords provided'})
    
    results = load_results()
    search_results = {}
    
    for keyword in keywords:
        search_results[keyword] = []
        
        for doc in results:
            full_text = doc.get('full_text', '')
            matches = analyzer.search_keywords(full_text, [keyword])
            
            if matches.get(keyword):
                search_results[keyword].append({
                    'filename': doc['filename'],
                    'page': doc['page'],
                    'matches': matches[keyword],
                    'document_type': doc.get('document_type', 'Unknown'),
                    'image_path': doc.get('image_path', '')
                })
    
    return jsonify(search_results)

@app.route('/document/<int:doc_id>')
def view_document(doc_id):
    """View individual document details"""
    results = load_results()
    
    if doc_id >= len(results):
        return "Document not found", 404
    
    document = results[doc_id]
    return render_template('document.html', document=document, doc_id=doc_id)

@app.route('/api/analyze_new', methods=['POST'])
def analyze_new():
    """Analyze new documents"""
    global analyzer
    
    if not analyzer:
        analyzer = OllamaAnalyzer()
    
    if not analyzer.test_connection():
        return jsonify({'error': 'Cannot connect to Ollama'})
    
    processor = DocumentProcessor(analyzer)
    results = processor.process_pdf_folder("source")
    
    if results:
        processor.save_results()
        return jsonify({'success': True, 'documents_processed': len(results)})
    else:
        return jsonify({'error': 'No documents found to process'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)