from datetime import datetime, timedelta
from django.http import HttpResponse
import csv
import xlsxwriter
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
import calendar
from decimal import Decimal

class ExportUtils:
    """Utils pour l'export des données"""
    
    @staticmethod
    def export_to_csv(data, filename):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'
        
        # Créer un writer CSV avec gestion de l'UTF-8
        response.write('\ufeff')  # BOM pour Excel
        writer = csv.writer(response, delimiter=';')
        
        # Écrire l'en-tête selon le type de données
        if isinstance(data, dict):
            writer.writerow(['Statistique', 'Valeur'])
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    writer.writerow([key, str(value)])
                else:
                    writer.writerow([key, value])
        elif isinstance(data, list):
            if data and isinstance(data[0], dict):
                # Exporter une liste de dictionnaires
                fieldnames = data[0].keys()
                writer.writerow(fieldnames)
                for item in data:
                    writer.writerow([item.get(field, '') for field in fieldnames])
            else:
                writer.writerow(['Données'])
                for item in data:
                    writer.writerow([item])
        else:
            writer.writerow(['Données'])
            writer.writerow([data])
        
        return response
    
    @staticmethod
    def export_to_excel(data, filename):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet('Rapport')
        
        # Formats
        header_format = workbook.add_format({
            'bold': True, 
            'bg_color': '#D3D3D3',
            'border': 1
        })
        currency_format = workbook.add_format({'num_format': '#,##0.00 XOF'})
        number_format = workbook.add_format({'num_format': '#,##0'})
        
        # Écrire les données
        if isinstance(data, dict):
            worksheet.write(0, 0, 'Statistique', header_format)
            worksheet.write(0, 1, 'Valeur', header_format)
            row = 1
            for key, value in data.items():
                worksheet.write(row, 0, str(key))
                if isinstance(value, (int, float)):
                    if 'revenue' in key.lower() or 'price' in key.lower():
                        worksheet.write(row, 1, float(value), currency_format)
                    else:
                        worksheet.write(row, 1, float(value), number_format)
                else:
                    worksheet.write(row, 1, str(value))
                row += 1
            
            worksheet.set_column(0, 0, 30)
            worksheet.set_column(1, 1, 20)
            
        elif isinstance(data, list) and data and isinstance(data[0], dict):
            # Liste de dictionnaires
            headers = list(data[0].keys())
            for col, header in enumerate(headers):
                worksheet.write(0, col, header, header_format)
            
            for row, item in enumerate(data, 1):
                for col, key in enumerate(headers):
                    value = item.get(key, '')
                    if isinstance(value, (int, float)):
                        if 'revenue' in key.lower() or 'price' in key.lower():
                            worksheet.write(row, col, float(value), currency_format)
                        else:
                            worksheet.write(row, col, float(value), number_format)
                    else:
                        worksheet.write(row, col, str(value))
            
            # Ajuster la largeur des colonnes
            for col in range(len(headers)):
                worksheet.set_column(col, col, 15)
        
        else:
            worksheet.write(0, 0, 'Données', header_format)
            worksheet.write(1, 0, str(data))
        
        workbook.close()
        output.seek(0)
        
        response = HttpResponse(
            output.read(), 
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}.xlsx"'
        return response
    
    @staticmethod
    def export_to_pdf(data, filename):
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'
        
        doc = SimpleDocTemplate(response, pagesize=A4, topMargin=0.5*inch)
        elements = []
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=16,
            spaceAfter=30,
            alignment=1
        )
        
        # Titre
        elements.append(Paragraph("Rapport Statistiques Hôtel", title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # Date de génération
        elements.append(Paragraph(
            f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}", 
            styles['Normal']
        ))
        elements.append(Spacer(1, 0.3*inch))
        
        # Données
        if isinstance(data, dict):
            table_data = [['Statistique', 'Valeur']]
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    table_data.append([str(key), str(value)])
                else:
                    table_data.append([str(key), str(value)])
            
            table = Table(table_data, colWidths=[3*inch, 2*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1')),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
            ]))
            elements.append(table)
        
        elif isinstance(data, list) and data and isinstance(data[0], dict):
            # Liste de dictionnaires
            headers = list(data[0].keys())
            table_data = [headers]
            
            for item in data:
                row = [str(item.get(header, '')) for header in headers]
                table_data.append(row)
            
            col_widths = [1.5*inch] * len(headers)
            table = Table(table_data, colWidths=col_widths)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
            ]))
            elements.append(table)
        
        else:
            elements.append(Paragraph(str(data), styles['Normal']))
        
        elements.append(Spacer(1, 0.3*inch))
        
        # Pied de page
        elements.append(Paragraph(
            "Hôtel Sénégalais - Système de Gestion", 
            styles['Italic']
        ))
        
        doc.build(elements)
        return response

class DateUtils:
    """Utils pour la gestion des dates"""
    
    @staticmethod
    def get_date_range(filter_type):
        today = datetime.now().date()
        
        if filter_type == 'today':
            return today, today
        elif filter_type == 'yesterday':
            yesterday = today - timedelta(days=1)
            return yesterday, yesterday
        elif filter_type == 'week':
            start_week = today - timedelta(days=today.weekday())
            return start_week, today
        elif filter_type == 'month':
            start_month = today.replace(day=1)
            return start_month, today
        elif filter_type == 'quarter':
            quarter = (today.month - 1) // 3
            start_month = quarter * 3 + 1
            start_quarter = today.replace(month=start_month, day=1)
            return start_quarter, today
        elif filter_type == 'year':
            start_year = today.replace(month=1, day=1)
            return start_year, today
        elif filter_type == 'all':
            return today - timedelta(days=365), today
        else:
            return today - timedelta(days=30), today
    
    @staticmethod
    def get_month_range(year, month):
        """Retourne le début et la fin d'un mois donné"""
        start_date = datetime(year, month, 1).date()
        end_date = datetime(year, month, calendar.monthrange(year, month)[1]).date()
        return start_date, end_date
    
    @staticmethod
    def get_previous_period(start_date, end_date):
        """Retourne la période précédente de même durée"""
        duration = (end_date - start_date).days
        prev_end_date = start_date - timedelta(days=1)
        prev_start_date = prev_end_date - timedelta(days=duration)
        return prev_start_date, prev_end_date
    
    @staticmethod
    def get_last_n_months(n=6):
        """Retourne les n derniers mois"""
        today = datetime.now().date()
        months = []
        
        for i in range(n):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            months.append(month_date)
        
        return sorted(months)
    
    @staticmethod
    def format_period(start_date, end_date):
        """Formate une période pour l'affichage"""
        if start_date == end_date:
            return start_date.strftime('%d/%m/%Y')
        elif start_date.month == end_date.month and start_date.year == end_date.year:
            return f"{start_date.strftime('%d')}-{end_date.strftime('%d/%m/%Y')}"
        else:
            return f"{start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}"