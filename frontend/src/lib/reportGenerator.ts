import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import { api } from './api';

export const generatePdfReport = async (targetDomain?: string) => {
  try {
    const params: any = { limit: '1000', sort_by: 'risk_score', order: 'desc' };
    if (targetDomain) {
      params.target = targetDomain;
    }
    
    const response = await api.getAssets(params);
    const allAssets = response.items;
    
    // Calculate stats dynamically for the report
    const totalAssets = allAssets.length;
    const aliveHosts = allAssets.filter((a: any) => a.status === 'alive').length;
    const totalOpenPorts = allAssets.reduce((sum: number, a: any) => sum + (a.open_ports?.length || 0), 0);
    const criticalAssets = allAssets.filter((a: any) => a.risk_score >= 90).length;

    const doc = new jsPDF();
    
    // Header Block
    doc.setFillColor(15, 20, 30);
    doc.rect(0, 0, 210, 45, 'F');
    
    doc.setTextColor(0, 240, 255);
    doc.setFontSize(26);
    doc.setFont("helvetica", "bold");
    doc.text('AtlasASM', 14, 22);
    
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(16);
    doc.setFont("helvetica", "normal");
    const title = targetDomain ? `Security Report: ${targetDomain}` : 'Executive Security Report';
    doc.text(title, 14, 32);
    
    doc.setFontSize(10);
    doc.setTextColor(150, 150, 160);
    doc.text(`Generated: ${new Date().toLocaleString()}`, 130, 25);
    
    // Executive Summary Section
    doc.setTextColor(30, 30, 40);
    doc.setFontSize(16);
    doc.setFont("helvetica", "bold");
    doc.text('Attack Surface Overview', 14, 60);
    
    // Stat boxes
    const startY = 70;
    
    doc.setFontSize(10);
    doc.setTextColor(100, 100, 100);
    doc.setFont("helvetica", "normal");
    
    // Box 1
    doc.text('Total Assets', 14, startY);
    doc.setFontSize(20);
    doc.setTextColor(0, 100, 255);
    doc.setFont("helvetica", "bold");
    doc.text(`${totalAssets}`, 14, startY + 9);
    
    // Box 2
    doc.setFontSize(10);
    doc.setTextColor(100, 100, 100);
    doc.setFont("helvetica", "normal");
    doc.text('Alive Hosts', 64, startY);
    doc.setFontSize(20);
    doc.setTextColor(0, 200, 100);
    doc.setFont("helvetica", "bold");
    doc.text(`${aliveHosts}`, 64, startY + 9);
    
    // Box 3
    doc.setFontSize(10);
    doc.setTextColor(100, 100, 100);
    doc.setFont("helvetica", "normal");
    doc.text('Open Ports', 114, startY);
    doc.setFontSize(20);
    doc.setTextColor(250, 150, 0);
    doc.setFont("helvetica", "bold");
    doc.text(`${totalOpenPorts}`, 114, startY + 9);
    
    // Box 4
    doc.setFontSize(10);
    doc.setTextColor(100, 100, 100);
    doc.setFont("helvetica", "normal");
    doc.text('Critical Risks', 164, startY);
    doc.setFontSize(20);
    doc.setTextColor(255, 50, 50);
    doc.setFont("helvetica", "bold");
    doc.text(`${criticalAssets}`, 164, startY + 9);
    
    // Line separator
    doc.setDrawColor(230, 230, 230);
    doc.line(14, startY + 20, 196, startY + 20);
    
    // Top Risky Assets Table
    doc.setFontSize(16);
    doc.setTextColor(30, 30, 40);
    doc.setFont("helvetica", "bold");
    doc.text('Comprehensive Asset Inventory', 14, startY + 35);
    
    const tableData = allAssets.map((a: any) => [
      a.subdomain,
      a.status.toUpperCase(),
      a.risk_score.toString(),
      a.open_ports.join(', ') || 'None'
    ]);
    
    autoTable(doc, {
      startY: startY + 42,
      head: [['Subdomain', 'Status', 'Risk Score', 'Open Ports']],
      body: tableData,
      theme: 'grid',
      headStyles: { fillColor: [20, 20, 30], textColor: [255, 255, 255], fontStyle: 'bold' },
      alternateRowStyles: { fillColor: [248, 250, 252] },
      styles: { fontSize: 10, cellPadding: 6 },
      columnStyles: {
        2: { fontStyle: 'bold' } 
      },
      didParseCell: function(data) {
        if (data.section === 'body' && data.column.index === 2) {
          const score = parseInt(data.cell.raw as string);
          if (score >= 70) {
            data.cell.styles.textColor = [239, 68, 68]; // Red for critical
          } else if (score >= 40) {
            data.cell.styles.textColor = [249, 115, 22]; // Orange for high
          } else {
            data.cell.styles.textColor = [34, 197, 94]; // Green for low
          }
        }
      }
    });
    
    // Footer
    const pageCount = (doc as any).internal.getNumberOfPages();
    for (let i = 1; i <= pageCount; i++) {
      doc.setPage(i);
      doc.setFontSize(8);
      doc.setFont("helvetica", "normal");
      doc.setTextColor(150, 150, 150);
      doc.text(
        `AtlasASM Security - Confidential - Page ${i} of ${pageCount}`,
        14,
        doc.internal.pageSize.getHeight() - 10
      );
    }
    
    const filename = targetDomain 
      ? `AtlasASM_${targetDomain}_${new Date().toISOString().split('T')[0]}.pdf`
      : `AtlasASM_Report_${new Date().toISOString().split('T')[0]}.pdf`;
      
    doc.save(filename);
    return true;
  } catch (err) {
    console.error("Failed to generate report", err);
    throw err;
  }
};
