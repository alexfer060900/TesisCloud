import markdown
from docx import Document
from docx.shared import Pt

# Read the markdown file
with open('INFORME_SEMANAS_1-7.md', 'r', encoding='utf-8') as f:
    md_content = f.read()

# Convert markdown to HTML
html_content = markdown.markdown(md_content, extensions=['tables', 'fenced_code', 'codehilite'])

# Create a Document
doc = Document()

# Set default font
style = doc.styles['Normal']
font = style.font
font.name = 'Calibri'
font.size = Pt(11)

# Add title
doc.add_heading('Informe de Actividades — Semanas 1 a 7', level=0)

# Simple paragraph-by-paragraph approach
# Split by headings and add them
lines = md_content.split('\n')
current_heading_level = 0

for line in lines:
    # Handle headings
    if line.startswith('# '):
        doc.add_heading(line[2:].strip(), level=1)
    elif line.startswith('## '):
        doc.add_heading(line[3:].strip(), level=2)
    elif line.startswith('### '):
        doc.add_heading(line[4:].strip(), level=3)
    elif line.startswith('#### '):
        doc.add_heading(line[5:].strip(), level=4)
    elif line.startswith('**') and line.endswith('**'):
        # Bold text
        p = doc.add_paragraph()
        run = p.add_run(line.strip('*').strip())
        run.bold = True
    elif line.startswith('- ') and not line[2:].startswith('#'):
        # Bullet point
        doc.add_paragraph(line[2:].strip(), style='List Bullet')
    elif line and not line.startswith('|') and not line.startswith('```'):
        # Regular paragraph
        if line.strip():
            p = doc.add_paragraph(line.strip())
            # Add spacing
            p.paragraph_format.space_after = Pt(6)

# Save the document
doc.save('INFORME_SEMANAS_1-7.docx')
print("Documento .docx creado exitosamente")