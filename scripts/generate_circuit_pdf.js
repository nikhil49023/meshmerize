const { chromium } = require('/home/nikhil/Desktop/vitt-landing-page/node_modules/playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();

  const htmlPath = path.resolve('/mnt/faststorage/MAZE/docs/circuit_diagram_and_pin_mapping.html');
  const pdfPath = path.resolve('/mnt/faststorage/MAZE/docs/circuit_diagram_and_pin_mapping.pdf');
  const reportPdfPath = path.resolve('/mnt/faststorage/MAZE/reports/circuit/circuit_diagram_and_pin_mapping.pdf');

  console.log(`Loading HTML from: ${htmlPath}`);
  await page.goto(`file://${htmlPath}`, { waitUntil: 'networkidle' });

  // Allow web fonts (Google Fonts) and KaTeX math to fully render
  await page.waitForTimeout(3000);

  await page.pdf({
    path: pdfPath,
    format: 'A4',
    printBackground: true,
    margin: { top: '0mm', bottom: '0mm', left: '0mm', right: '0mm' },
    scale: 0.95,
  });

  // Also copy to reports/circuit/
  fs.copyFileSync(pdfPath, reportPdfPath);

  console.log(`PDF successfully generated:`);
  console.log(`- ${pdfPath}`);
  console.log(`- ${reportPdfPath}`);

  await browser.close();
})();
