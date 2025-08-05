#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module Description: converts a list of pdf's into text
Author: Kevin Hammond
Date: 2025-June
"""

from pdf2image import convert_from_path
import pytesseract
from PIL import Image
import os
import sys
import argparse
import re
import dateparser

# Paths
source_folder = "source"
output_folder = "output"
temp_image_folder = "temp_images"


def make_dirs(dirs: list[str]):
    for dir in dirs:
        os.makedirs(dir, exist_ok=True)

def extract_date(text):
    date_patterns = re.findall(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\w+ \d{1,2}, \d{4})\b", text)
    for raw_date in date_patterns:
        try:
            parsed = dateparser.parse(raw_date, fuzzy=True)
            return parsed.strftime("%Y-%m-%d")
        except:
            continue
    return "UnknownDate"

def classify_subject(text):
    text_l = text.lower()
    if "invoice" in text_l:
        return "invoice"
    elif "receipt" in text_l:
        return "receipt"
    elif "report" in text_l:
        return "report"
    elif "dear" in text_l or "regards" in text_l:
        return "letter"
    else:
        return "unknown"


def get_text(filename, page):
    text = pytesseract.image_to_string(Image.open(filename))

    print(f"\n--- Text from {filename} (Page {page+1}) ----\n")
    print(text)
    return text


def convert_from_pdf(source_folder, filename):
    """
    Convert PDF to text and return organized data structure.
    
    Returns:
        list[dict]: List of dictionaries containing:
            - source_folder: Source directory path
            - filename: Original PDF filename
            - text: Extracted text content
            - page: Page number (1-based)
            - image_path: Path to generated PNG image
    """
    output: list[dict] = []
    file_path = os.path.join(source_folder, filename)
    print(f"Processing file: {file_path}")
    pages = convert_from_path(file_path, dpi=300)
    
    for i, page_image in enumerate(pages):
        output_path = os.path.join(output_folder, f"{filename}_{i+1}.png")
        page_image.save(output_path, "PNG")
        print(f"Saved: {output_path}")

        text = get_text(output_path, i)

        page_data = {
            'source_folder': source_folder,
            'filename': filename,
            'text': text,
            'page': i + 1,  # 1-based page numbering
            'image_path': output_path
        }
        
        output.append(page_data)

    return output
        # date_str = extract_date(text)
        # subject = classify_subject(text)

        # # Save OCR text to file
        # base = os.path.splitext(filename)[0]
        # out_filename = f"{base}_{subject}_pg{i+1}_{date_str}.txt"
        # out_path = os.path.join(output_text_folder, out_filename)

        # with open(out_path, "w") as f:
        #     f.write(text)


def main():
    make_dirs([temp_image_folder, output_folder])

    source: list[dict] = []

    for filename in os.listdir(source_folder):
        if filename.endswith("pdf"):

            result = convert_from_pdf(source_folder, filename)

            source.extend(result)

    print(f"Total pages processed: {len(source)}")
    
    # Example of accessing the organized data
    for page_data in source:
        print(f"\nFile: {page_data['filename']}")
        print(f"Page: {page_data['page']}")
        print(f"Source: {page_data['source_folder']}")
        print(f"Text preview: {page_data['text'][:100]}...")



if __name__ == "__main__":
    main()
