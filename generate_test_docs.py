import os
from fpdf import FPDF
from pypdf import PdfWriter

docs_dir = os.path.join(os.path.dirname(__file__), "documents")
os.makedirs(docs_dir, exist_ok=True)

# 1. Generate text file
txt_path = os.path.join(docs_dir, "test.txt")
with open(txt_path, "w", encoding="utf-8") as f:
    f.write("This is a simple text document.\\nIt contains some facts about our company emissions.\\n")

# 2. Generate multi-page PDF
pdf = FPDF()
# Page 1
pdf.add_page()
pdf.set_font("Arial", size=12)
pdf.cell(200, 10, txt="Page 1: Sustainability Report 2026", ln=1, align='C')
pdf.cell(200, 10, txt="Our emissions dropped by 5% this year.", ln=1)

# Page 2
pdf.add_page()
pdf.cell(200, 10, txt="Page 2: Operations Data", ln=1, align='C')
pdf.cell(200, 10, txt="100% of our packaging is recyclable.", ln=1)

# Page 3
pdf.add_page()
pdf.cell(200, 10, txt="Page 3: Future Outlook", ln=1, align='C')
pdf.cell(200, 10, txt="We plan to be carbon neutral by 2030.", ln=1)

sample_pdf_path = os.path.join(docs_dir, "sample.pdf")
pdf.output(sample_pdf_path)

# 3. Generate "scanned" / empty dummy PDF (no text objects)
# A truly empty PDF will have pages but no text strings
scanned_pdf_path = os.path.join(docs_dir, "scanned_dummy.pdf")
writer = PdfWriter()
writer.add_blank_page(width=72, height=72)
with open(scanned_pdf_path, "wb") as f:
    writer.write(f)

print("Generated test documents successfully in 'documents/' directory.")
