#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced web interface focusing on organization analysis
"""

from flask import Flask, render_template, jsonify, request
import json
import os
from collections import defaultdict

app = Flask(__name__)

def load_analysis_results():
    """Load the grouped analysis results"""
    try:
        with open('analysis_results_grouped.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        try:
            with open('analysis_results.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return []

def get_organization_summary(results):
    """Get a summary of all organizations grouped by type"""
    all_grouped_orgs = {}
    org_document_count = defaultdict(int)
    
    for result in results:
        entities = result.get('entities', {})
        
        # Count documents per organization
        for org in entities.get('organizations', []):
            org_document_count[org] += 1
        
        # Collect grouped organizations
        if 'grouped_organizations' in entities:
            for canonical, variants in entities['grouped_organizations'].items():
                if canonical not in all_grouped_orgs:
                    all_grouped_orgs[canonical] = set()
                all_grouped_orgs[canonical].update(variants)
    
    # Convert sets to lists and add document counts
    summary = {}
    for canonical, variants in all_grouped_orgs.items():
        total_docs = sum(org_document_count[variant] for variant in variants)
        summary[canonical] = {
            'variants': sorted(list(variants)),
            'document_count': total_docs,
            'variant_count': len(variants)
        }
    
    return summary

@app.route('/')
def index():
    """Main page showing organization analysis"""
    results = load_analysis_results()
    org_summary = get_organization_summary(results)
    
    # Sort by document count (most frequent first)
    sorted_orgs = sorted(org_summary.items(), 
                        key=lambda x: x[1]['document_count'], 
                        reverse=True)
    
    return render_template('organizations.html', 
                         organizations=sorted_orgs,
                         total_documents=len(results),
                         total_org_groups=len(org_summary))

@app.route('/api/organizations')
def api_organizations():
    """API endpoint for organization data"""
    results = load_analysis_results()
    org_summary = get_organization_summary(results)
    return jsonify(org_summary)

@app.route('/api/search_organization')
def api_search_organization():
    """Search for documents containing a specific organization"""
    org_name = request.args.get('org', '')
    results = load_analysis_results()
    
    matching_docs = []
    for result in results:
        entities = result.get('entities', {})
        organizations = entities.get('organizations', [])
        
        # Check if any organization matches (case-insensitive)
        if any(org_name.lower() in org.lower() for org in organizations):
            matching_docs.append({
                'filename': result['filename'],
                'page': result['page'],
                'document_type': result['document_type'],
                'organizations': organizations,
                'text_preview': result.get('text_preview', '')
            })
    
    return jsonify(matching_docs)

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    # Create the HTML template
    html_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Organization Analysis</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .header { text-align: center; margin-bottom: 30px; }
        .stats { display: flex; justify-content: space-around; margin-bottom: 30px; }
        .stat-box { background: #e3f2fd; padding: 15px; border-radius: 5px; text-align: center; }
        .stat-number { font-size: 24px; font-weight: bold; color: #1976d2; }
        .org-group { margin-bottom: 20px; border: 1px solid #ddd; border-radius: 5px; overflow: hidden; }
        .org-header { background: #f8f9fa; padding: 15px; cursor: pointer; display: flex; justify-content: between; align-items: center; }
        .org-header:hover { background: #e9ecef; }
        .org-title { font-weight: bold; font-size: 18px; }
        .org-count { background: #007bff; color: white; padding: 4px 8px; border-radius: 12px; font-size: 12px; margin-left: 10px; }
        .org-variants { padding: 15px; background: white; display: none; }
        .variant { background: #f8f9fa; margin: 5px 0; padding: 8px; border-radius: 3px; border-left: 3px solid #007bff; }
        .search-box { margin-bottom: 20px; }
        .search-input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-size: 16px; }
        .toggle-btn { background: none; border: none; font-size: 18px; cursor: pointer; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Organization Analysis Dashboard</h1>
            <p>Analysis of organizations found in your documents</p>
        </div>
        
        <div class="stats">
            <div class="stat-box">
                <div class="stat-number">{{ total_documents }}</div>
                <div>Total Documents</div>
            </div>
            <div class="stat-box">
                <div class="stat-number">{{ total_org_groups }}</div>
                <div>Organization Groups</div>
            </div>
            <div class="stat-box">
                <div class="stat-number">{{ organizations|length }}</div>
                <div>Unique Organizations</div>
            </div>
        </div>
        
        <div class="search-box">
            <input type="text" class="search-input" placeholder="Search organizations..." id="searchInput">
        </div>
        
        <div id="organizationList">
            {% for org_name, org_data in organizations %}
            <div class="org-group" data-org-name="{{ org_name.lower() }}">
                <div class="org-header" onclick="toggleVariants('{{ loop.index }}')">
                    <div>
                        <span class="org-title">{{ org_name }}</span>
                        <span class="org-count">{{ org_data.document_count }} docs</span>
                        {% if org_data.variant_count > 1 %}
                        <span class="org-count" style="background: #28a745;">{{ org_data.variant_count }} variants</span>
                        {% endif %}
                    </div>
                    <button class="toggle-btn" id="btn{{ loop.index }}">▼</button>
                </div>
                <div class="org-variants" id="variants{{ loop.index }}">
                    {% for variant in org_data.variants %}
                    <div class="variant">{{ variant }}</div>
                    {% endfor %}
                </div>
            </div>
            {% endfor %}
        </div>
    </div>
    
    <script>
        function toggleVariants(index) {
            const variants = document.getElementById('variants' + index);
            const btn = document.getElementById('btn' + index);
            
            if (variants.style.display === 'none' || variants.style.display === '') {
                variants.style.display = 'block';
                btn.textContent = '▲';
            } else {
                variants.style.display = 'none';
                btn.textContent = '▼';
            }
        }
        
        // Search functionality
        document.getElementById('searchInput').addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            const orgGroups = document.querySelectorAll('.org-group');
            
            orgGroups.forEach(group => {
                const orgName = group.getAttribute('data-org-name');
                const variants = group.querySelectorAll('.variant');
                let hasMatch = orgName.includes(searchTerm);
                
                // Also search in variants
                variants.forEach(variant => {
                    if (variant.textContent.toLowerCase().includes(searchTerm)) {
                        hasMatch = true;
                    }
                });
                
                group.style.display = hasMatch ? 'block' : 'none';
            });
        });
        
        // Expand all groups with multiple variants by default
        {% for org_name, org_data in organizations %}
        {% if org_data.variant_count > 1 %}
        toggleVariants('{{ loop.index }}');
        {% endif %}
        {% endfor %}
    </script>
</body>
</html>'''
    
    with open('templates/organizations.html', 'w', encoding='utf-8') as f:
        f.write(html_template)
    
    print("Organization analysis web interface starting...")
    print("Visit http://localhost:5001 to view the organization analysis")
    app.run(debug=True, port=5001)