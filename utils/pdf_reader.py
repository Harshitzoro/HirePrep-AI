import fitz

def extract_text_from_pdf(pdf_path):
    """
    Extract all text from a PDF file.

    Parameters:
        pdf_path (str): Path to the PDF file.

    Returns:
        str: Extracted text.
    """

    # Open PDF
    document = fitz.open(pdf_path)

    try:
        text = ""
        for page in document:
            text += page.get_text()
        text = text.strip()
        lines = text.splitlines()
        clean_lines = []
        for line in lines:

            line = line.strip()

            if line:
                clean_lines.append(line)
        clean_text = "\n".join(clean_lines)

        return clean_text
    finally:
        document.close()
