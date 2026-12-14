import io
import logging
from fpdf import FPDF

logger = logging.getLogger(__name__)


class ActaPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.cell(0, 10, "REPUBLICA DEL ECUADOR", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "B", 12)
        self.cell(0, 8, "PODER JUDICIAL", align="C", new_x="LMARGIN", new_y="NEXT")
        self.line(10, self.get_y() + 2, 200, self.get_y() + 2)
        self.ln(6)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Plataforma Judicial - Pagina {self.page_no()}/{{nb}}", align="C")

    def section_title(self, title):
        self.set_font("Helvetica", "B", 11)
        self.set_fill_color(230, 230, 230)
        self.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT", fill=True)
        self.ln(2)

    def field(self, label, value):
        self.set_font("Helvetica", "B", 10)
        self.cell(50, 6, f"{label}:", new_x="RIGHT")
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, 6, str(value) if value else "No especificado")
        self.ln(1)

    def body_text(self, text):
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, 6, str(text) if text else "No especificado")
        self.ln(2)


def generate_acta_pdf(act_content: dict, meeting_info: dict = None, is_validated: bool = False, validated_by_name: str = None) -> bytes:
    acta = act_content.get("acta_judicial", act_content)

    pdf = ActaPDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    if is_validated:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(21, 128, 61)
        pdf.cell(0, 8, "*** ACTA VALIDADA ***", align="C", new_x="LMARGIN", new_y="NEXT")
        if validated_by_name:
            pdf.set_font("Helvetica", "I", 9)
            pdf.cell(0, 6, f"Validada por: {validated_by_name}", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)

    pdf.set_font("Helvetica", "B", 13)
    title = acta.get("tipo_diligencia", "ACTA JUDICIAL")
    pdf.cell(0, 10, title.upper(), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    if meeting_info:
        pdf.section_title("DATOS DE LA DILIGENCIA")
        if meeting_info.get("case_number"):
            pdf.field("Numero de caso", meeting_info["case_number"])
        if meeting_info.get("court_name"):
            pdf.field("Unidad judicial", meeting_info["court_name"])
        if meeting_info.get("judge_name"):
            pdf.field("Juez", meeting_info["judge_name"])
        if meeting_info.get("title"):
            pdf.field("Asunto", meeting_info["title"])
        pdf.ln(2)

    pdf.section_title("INFORMACION GENERAL")
    pdf.field("Marco normativo", acta.get("marco_normativo", "No especificado"))
    pdf.field("Fecha de registro", acta.get("fecha_registro", "No especificado"))
    if acta.get("unidad_judicial"):
        pdf.field("Unidad judicial", acta["unidad_judicial"])
    pdf.ln(2)

    comparecientes = acta.get("comparecientes", [])
    if comparecientes:
        pdf.section_title("COMPARECIENTES")
        for i, comp in enumerate(comparecientes, 1):
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 6, f"{i}. {comp.get('nombre_identificado', 'No identificado')}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            if comp.get("calidad_procesal"):
                pdf.cell(10, 5, "", new_x="RIGHT")
                pdf.cell(0, 5, f"Calidad procesal: {comp['calidad_procesal']}", new_x="LMARGIN", new_y="NEXT")
            if comp.get("identificacion_simulada"):
                pdf.cell(10, 5, "", new_x="RIGHT")
                pdf.cell(0, 5, f"Identificacion: {comp['identificacion_simulada']}", new_x="LMARGIN", new_y="NEXT")
            if comp.get("representacion"):
                pdf.cell(10, 5, "", new_x="RIGHT")
                pdf.cell(0, 5, f"Representacion: {comp['representacion']}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        pdf.ln(2)

    desarrollo = acta.get("desarrollo", {})
    if desarrollo:
        pdf.section_title("DESARROLLO DE LA DILIGENCIA")
        if desarrollo.get("resumen_tecnico_juridico"):
            pdf.body_text(desarrollo["resumen_tecnico_juridico"])
        if desarrollo.get("observaciones_secretariales"):
            pdf.set_font("Helvetica", "BI", 10)
            pdf.cell(0, 6, "Observaciones secretariales:", new_x="LMARGIN", new_y="NEXT")
            pdf.body_text(desarrollo["observaciones_secretariales"])

    resoluciones = acta.get("resoluciones_o_acuerdos", [])
    if resoluciones:
        pdf.section_title("RESOLUCIONES Y ACUERDOS")
        for res in resoluciones:
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(0, 6, res.get("codigo_resolucion", "RES"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 6, res.get("descripcion", "No especificado"))
            pdf.ln(2)

    pdf_output = pdf.output(dest='S')
    return bytes(pdf_output)
