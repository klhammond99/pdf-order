# PDF Order - AI-Powered Document Analysis

A Python-based tool for analyzing PDF documents using Ollama AI to extract and categorize organizations, entities, and other key information.

## Features

- **PDF Processing**: Converts PDF documents to text and images for analysis
- **AI-Powered Entity Extraction**: Uses Ollama to identify names, dates, organizations, locations, amounts, and keywords
- **Automatic Organization Categorization**: Intelligently categorizes organizations into types (healthcare, financial, government, service, utility, education, retail)
- **Organization Name Normalization**: AI-based normalization of organization names for consistent grouping
- **Document Classification**: Automatically classifies document types (invoice, receipt, letter, report, etc.)
- **Web Interface**: Browse and search through analyzed documents
- **Keyword Search**: Search across all processed documents for specific terms

## Requirements

- Python 3.7+
- Ollama running locally (default: http://localhost:11434)
- System dependencies for PDF processing (see Installation)

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Install system dependencies:**
   
   **macOS:**
   ```bash
   brew install tesseract poppler
   ```
   
   **Ubuntu/Debian:**
   ```bash
   sudo apt-get install tesseract-ocr poppler-utils
   ```

3. **Install and start Ollama:**
   ```bash
   # Install Ollama (visit https://ollama.ai for instructions)
   # Pull a model (default is llama3.2)
   ollama pull llama3.2
   
   # Start Ollama service
   ollama serve
   ```

## Usage

### Basic Document Analysis

1. **Place PDF files** in the `source/` directory

2. **Run the analyzer:**
   ```bash
   python ollama_analyzer.py
   ```

3. **View results:**
   - Console output shows categorized organizations and summary
   - Results saved to `analysis_results.json`
   - Images saved to `output_images/`

### Web Interface

Launch the web interface to browse and search documents:

```bash
python web_interface.py
```

Then open http://localhost:5000 in your browser.

### Organization-Focused Analysis

For organization-specific analysis and grouping:

```bash
python organize_by_organization.py
```

## AI-Powered Features

### Organization Categorization

The system automatically categorizes organizations into:

- **Healthcare**: Medical facilities, hospitals, clinics, healthcare providers
- **Financial**: Banks, credit unions, investment firms, insurance companies
- **Government**: Federal, state, local government agencies and departments
- **Service**: Service providers, contractors, professional services
- **Utility**: Utility companies, telecommunications, energy providers
- **Education**: Schools, universities, educational institutions
- **Retail**: Stores, restaurants, retail chains, e-commerce companies
- **Other**: Organizations that don't fit the above categories

### Organization Name Normalization

The AI automatically normalizes organization names by:
- Expanding common abbreviations (Corp → Corporation, Inc → Incorporated)
- Standardizing formatting and capitalization
- Removing unnecessary punctuation or formatting artifacts
- Preserving essential identifying information
- Handling departments and divisions properly

### Document Classification

Automatically classifies documents as:
- Invoice
- Receipt
- Letter/Correspondence
- Report
- Contract/Agreement
- Medical Record
- Legal Document
- Financial Statement
- Other

## Configuration

### Ollama Settings

You can customize the Ollama configuration in the code:

```python
analyzer = OllamaAnalyzer(
    model_name="llama3.2",  # Change model
    base_url="http://localhost:11434"  # Change Ollama URL
)
```

### Supported Models

The system works with various Ollama models:
- llama3.2 (default, recommended)
- llama3.1
- mistral
- codellama
- And other text generation models

## Output Structure

### Analysis Results JSON

```json
{
  "filename": "document.pdf",
  "page": 1,
  "document_type": "Invoice",
  "entities": {
    "names": ["John Smith"],
    "dates": ["2024-01-15"],
    "organizations": ["Acme Corporation"],
    "organization_categories": {
      "service": ["Acme Corporation"],
      "healthcare": [],
      "financial": []
    },
    "locations": ["123 Main St"],
    "amounts": ["$1,234.56"],
    "keywords": ["payment", "invoice"]
  }
}
```

## File Structure

```
pdf-order/
├── source/                 # Place PDF files here
├── output/                 # Processed text files
├── output_images/          # Converted PDF images
├── organized_by_organization/ # Organization-grouped results
├── templates/              # Web interface templates
├── ollama_analyzer.py      # Main analysis engine
├── convert_source.py       # PDF conversion utilities
├── web_interface.py        # Web interface
├── organize_by_organization.py # Organization grouping
└── requirements.txt        # Python dependencies
```

## Privacy and Security

This tool is designed to work entirely locally:
- No data is sent to external services
- All AI processing happens through your local Ollama instance
- No hardcoded personal information in the source code
- Suitable for sensitive document analysis

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

See LICENSE file for details.

## Troubleshooting

### Common Issues

**"Cannot connect to Ollama"**
- Ensure Ollama is running: `ollama serve`
- Check if the model is available: `ollama list`
- Verify the base URL in the configuration

**PDF conversion errors**
- Install system dependencies (tesseract, poppler)
- Check PDF file permissions and format

**Memory issues with large PDFs**
- Process PDFs in smaller batches
- Consider using a more powerful Ollama model
- Increase system memory allocation

### Performance Tips

- Use SSD storage for better I/O performance
- Ensure adequate RAM (8GB+ recommended)
- Use GPU acceleration with Ollama if available
- Process documents in batches for large collections