import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import { api } from './api';
import type { Asset } from '../types';

export const generatePdfReport = async (targetDomain?: string) => {
  try {
    const params: Record<string, string> = { limit: '1000', sort_by: 'risk_score', order: 'desc' };
    if (targetDomain) {
      params.target = targetDomain;
    }

    const response = await api.getAssets(params);
    const allAssets: Asset[] = response.items;

    const totalAssets = allAssets.length;
    const aliveHosts = allAssets.filter(a => a.status === 'alive').length;
    const criticalAssets = allAssets.filter(a => a.risk_score >= 90).length;
    const exposureCount = allAssets.reduce(
      (sum, a) =>
        sum +
        (a.exposed_secrets?.length || 0) +
        (a.exposed_paths?.length || 0) +
        (a.takeover_risk ? 1 : 0),
      0
    );

    const doc = new jsPDF();

    // Header Block
    doc.setFillColor(15, 20, 30);
    doc.rect(0, 0, 210, 45, 'F');

    doc.setTextColor(0, 240, 255);
    doc.setFontSize(26);
    doc.setFont('helvetica', 'bold');
    doc.text('AtlasASM', 14, 22);

    doc.setTextColor(255, 255, 255);
    doc.setFontSize(15);
    doc.setFont('helvetica', 'normal');
    const title = targetDomain ? `Attack Surface Report: ${targetDomain}` : 'Executive Security Report';
    doc.text(title, 14, 32);

    doc.setFontSize(9);
    doc.setTextColor(150, 150, 160);
    doc.text(`Generated: ${new Date().toLocaleString()}`, 132, 25);

    // Executive Summary
    doc.setTextColor(30, 30, 40);
    doc.setFontSize(15);
    doc.setFont('helvetica', 'bold');
    doc.text('Attack Surface & Posture Overview', 14, 58);

    const startY = 68;
    const drawStat = (label: string, value: string, x: number, rgb: [number, number, number]) => {
      doc.setFontSize(9);
      doc.setTextColor(100, 100, 100);
      doc.setFont('helvetica', 'normal');
      doc.text(label, x, startY);
      doc.setFontSize(18);
      doc.setTextColor(rgb[0], rgb[1], rgb[2]);
      doc.setFont('helvetica', 'bold');
      doc.text(value, x, startY + 9);
    };

    drawStat('Total Assets', `${totalAssets}`, 14, [0, 100, 255]);
    drawStat('Alive Hosts', `${aliveHosts}`, 62, [0, 180, 90]);
    drawStat('Verified Exposures', `${exposureCount}`, 110, [249, 115, 22]);
    drawStat('Critical Assets', `${criticalAssets}`, 162, [239, 68, 68]);

    doc.setDrawColor(230, 230, 230);
    doc.line(14, startY + 18, 196, startY + 18);

    // Asset Inventory Table (Stack + TLS + Security Headers + Risk)
    doc.setFontSize(14);
    doc.setTextColor(30, 30, 40);
    doc.setFont('helvetica', 'bold');
    doc.text('Asset Intelligence & Stack Inventory', 14, startY + 30);

    const tableData = allAssets.map(a => {
      const fe = a.service_stack?.frontend?.join(', ') || '';
      const be = a.service_stack?.backend?.join(', ') || '';
      const stackSummary =
        fe || be
          ? `${fe ? `FE: ${fe}` : ''}${fe && be ? ' | ' : ''}${be ? `BE: ${be}` : ''}`
          : a.tech_stack.slice(0, 3).join(', ') || '-';
      const tlsSummary =
        a.tls_expiry_days !== undefined && a.tls_expiry_days !== null
          ? `${a.tls_expiry_days}d`
          : a.tls_info?.tls_valid === false
          ? 'Invalid'
          : '-';
      const hdrGrade = a.security_header_grade || '-';
      const findings = a.risk_factors.slice(0, 3).join(', ') || 'None';

      return [a.subdomain, a.risk_score.toString(), hdrGrade, tlsSummary, stackSummary, findings];
    });

    autoTable(doc, {
      startY: startY + 36,
      head: [['Subdomain', 'Risk', 'Hdrs', 'TLS', 'Frontend / Backend Stack', 'Key Findings']],
      body: tableData,
      theme: 'grid',
      headStyles: { fillColor: [20, 20, 30], textColor: [255, 255, 255], fontStyle: 'bold', fontSize: 8 },
      alternateRowStyles: { fillColor: [248, 250, 252] },
      styles: { fontSize: 8, cellPadding: 4 },
      columnStyles: {
        1: { fontStyle: 'bold', halign: 'center' },
        2: { halign: 'center' },
        3: { halign: 'center' },
      },
      didParseCell: function (data) {
        if (data.section === 'body' && data.column.index === 1) {
          const score = parseInt(data.cell.raw as string, 10);
          if (score >= 70) data.cell.styles.textColor = [239, 68, 68];
          else if (score >= 40) data.cell.styles.textColor = [249, 115, 22];
          else data.cell.styles.textColor = [34, 197, 94];
        }
      },
    });

    // Critical Exposures Detail Section (Takeovers, Secrets, Exposed Paths)
    const exposedAssets = allAssets.filter(
      a => a.takeover_risk || (a.exposed_secrets?.length || 0) > 0 || (a.exposed_paths?.length || 0) > 0
    );

    if (exposedAssets.length > 0) {
      const finalY = (doc as any).lastAutoTable?.finalY || 140;
      const nextY = finalY > 230 ? 20 : finalY + 14;
      if (finalY > 230) doc.addPage();

      doc.setFontSize(13);
      doc.setTextColor(200, 30, 30);
      doc.setFont('helvetica', 'bold');
      doc.text('Critical Exposures & Secrets (Redacted)', 14, nextY);

      const expRows = exposedAssets.map(a => {
        const details: string[] = [];
        if (a.takeover_risk) details.push(`Takeover (${a.takeover_risk.provider})`);
        if (a.exposed_secrets?.length) {
          details.push(
            a.exposed_secrets.map(s => `${s.type}: ${s.redacted_value}`).join('; ')
          );
        }
        if (a.exposed_paths?.length) {
          details.push(`Paths: ${a.exposed_paths.map(p => p.path).join(', ')}`);
        }
        return [a.subdomain, details.join(' | ')];
      });

      autoTable(doc, {
        startY: nextY + 6,
        head: [['Subdomain', 'Exposure Details']],
        body: expRows,
        theme: 'grid',
        headStyles: { fillColor: [153, 27, 27], textColor: [255, 255, 255], fontSize: 8 },
        styles: { fontSize: 8, cellPadding: 4 },
      });
    }

    // Footer
    const pageCount = (doc as any).internal.getNumberOfPages();
    for (let i = 1; i <= pageCount; i++) {
      doc.setPage(i);
      doc.setFontSize(8);
      doc.setFont('helvetica', 'normal');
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
    console.error('Failed to generate report', err);
    throw err;
  }
};
