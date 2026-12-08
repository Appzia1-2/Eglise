// src/components/ChurchPrintModal.jsx

import React, { useState, useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import {
  Box,
  Button,
  Flex,
  HStack,
  Text,
  Dialog,
  Portal,
} from "@chakra-ui/react";
import { LuPrinter, LuX, LuDownload } from "react-icons/lu";
import html2canvas from "html2canvas";
import jsPDF from "jspdf";

// ============================================================
// THEME COLORS
// ============================================================
const RED = "#8B1A1A";
const RED_TABLE = "#C25A5A";
const RED_FRAME = "#B01818";
const RED_RIBBON_DARK = "#6B0F0F";
const RED_RIBBON_LIGHT = "#A01818";
const CREAM = "#FFFBF3";
const BROWN = "#4A2A1E";
const PRIMARY_RED = "#D7193F";
const DARK_RED = "#A50F2E";

// ============================================================
// ORNAMENTS & ICONS
// ============================================================
const ChurchIcon = () => (
  <svg width="100" height="100" viewBox="0 0 120 120" fill="none" style={{ marginTop: "-10px" }}>
    <path d="M60 5 V25 M50 15 H70" stroke={RED} strokeWidth="2" strokeLinecap="round" />
    <path d="M60 25 L75 45 L45 45 Z" stroke={RED} strokeWidth="1.5" fill={CREAM} />
    <path d="M50 45 V35 A3 3 0 0 1 56 35 V45" stroke={RED} strokeWidth="1.5" fill={CREAM} />
    <path d="M64 45 V35 A3 3 0 0 1 70 35 V45" stroke={RED} strokeWidth="1.5" fill={CREAM} />
    <path d="M45 45 V95 M75 45 V95" stroke={RED} strokeWidth="1.5" />
    <path d="M45 55 L25 70 V95 M75 55 L95 70 V95" stroke={RED} strokeWidth="1.5" />
    <path d="M25 95 V70 M95 95 V70" stroke={RED} strokeWidth="1.5" />
    <path d="M32 95 V75 A4 4 0 0 1 38 75 V95 Z" stroke={RED} strokeWidth="1.2" fill={CREAM} />
    <path d="M82 95 V75 A4 4 0 0 1 88 75 V95 Z" stroke={RED} strokeWidth="1.2" fill={CREAM} />
    <path d="M52 95 V70 A8 8 0 0 1 68 70 V95 Z" stroke={RED} strokeWidth="1.5" fill={CREAM} />
    <path d="M60 62 V95" stroke={RED} strokeWidth="1" />
    <path d="M55 70 A5 5 0 0 1 65 70" stroke={RED} strokeWidth="1" fill="none" />
    <path d="M15 95 H105" stroke={RED} strokeWidth="2" strokeLinecap="round" />
    <path d="M20 98 H100" stroke={RED} strokeWidth="1" strokeLinecap="round" />
    <path d="M60 95 V100" stroke={RED} strokeWidth="1.5" />
    <circle cx="60" cy="55" r="4" stroke={RED} strokeWidth="1.2" fill={CREAM} />
    <circle cx="60" cy="55" r="1.5" fill={RED} />
  </svg>
);

const CornerFlourish = ({ flip }) => {
  const transform =
    flip === "xy" ? "scale(-1, -1)" :
    flip === "x" ? "scale(-1, 1)" :
    flip === "y" ? "scale(1, -1)" : "none";
  return (
    <svg width="70" height="70" viewBox="0 0 90 90" style={{ transform, display: "block" }}>
      <g stroke={RED} strokeWidth="1.6" fill="none" strokeLinecap="round">
        <path d="M6 40 Q6 18 18 12 Q30 6 40 14 Q48 22 36 30 Q26 34 26 24 Q26 16 34 16" />
        <path d="M14 6 Q38 6 40 26" />
        <path d="M6 20 Q20 20 22 34" />
        <path d="M46 12 Q52 8 54 14 Q50 18 46 16 Z" fill={RED} stroke="none" />
        <path d="M12 46 Q8 52 14 54 Q18 50 16 46 Z" fill={RED} stroke="none" />
        <circle cx="34" cy="10" r="1.8" fill={RED} stroke="none" />
        <circle cx="10" cy="34" r="1.8" fill={RED} stroke="none" />
        <path d="M22 22 Q30 22 30 30 Q30 38 22 38" />
      </g>
    </svg>
  );
};

const RibbonTitle = ({ children }) => (
  <Box position="relative" display="inline-block">
    <Box position="absolute" left="-42px" top="50%" transform="translateY(-50%)" w="46px" h="46px" zIndex={1}>
      <svg viewBox="0 0 50 50" width="46" height="46">
        <path d="M48 25 Q38 12 28 14 Q18 16 18 25 Q18 34 28 36 Q38 38 48 25 Z M12 14 Q4 19 4 25 Q4 31 12 36 Q7 31 7 25 Q7 19 12 14 Z" fill={RED_RIBBON_DARK} stroke={RED} strokeWidth="1.2" />
      </svg>
    </Box>
    <Box position="absolute" right="-42px" top="50%" transform="translateY(-50%)" w="46px" h="46px" zIndex={1}>
      <svg viewBox="0 0 50 50" width="46" height="46">
        <path d="M2 25 Q12 12 22 14 Q32 16 32 25 Q32 34 22 36 Q12 38 2 25 Z M38 14 Q46 19 46 25 Q46 31 38 36 Q43 31 43 25 Q43 19 38 14 Z" fill={RED_RIBBON_DARK} stroke={RED} strokeWidth="1.2" />
      </svg>
    </Box>
    <Box
      position="relative" zIndex={2} px={14} py="6px"
      bg={`linear-gradient(to bottom, ${RED_RIBBON_LIGHT}, ${RED_RIBBON_DARK})`}
      color="white" fontSize={{ base: "20px", md: "26px" }} fontWeight="700" letterSpacing="2px"
      fontFamily="'Georgia', serif"
      style={{ clipPath: "polygon(16px 0, calc(100% - 16px) 0, 100% 50%, calc(100% - 16px) 100%, 16px 100%, 0 50%)" }}
    >
      {children}
    </Box>
  </Box>
);

const ChurchDivider = () => (
  <Flex align="center" justify="center" w="100%" my={4} px={10}>
    <Box flex="1" h="1px" bg={`linear-gradient(to right, transparent, ${RED_TABLE})`} />
    <Box mx={3} color={RED} fontSize="20px" lineHeight="1">✠</Box>
    <Box flex="1" h="1px" bg={`linear-gradient(to left, transparent, ${RED_TABLE})`} />
  </Flex>
);

// ============================================================
// SHARED SHEET PARTS
// ============================================================
const SheetHeader = ({ church, title, subtitle }) => (
  <Box>
    <Flex align="center" justify="center" gap={5} mt="10px" mb={1}>
      <ChurchIcon />
      <Box textAlign="center">
        <Text fontSize="28px" fontWeight="700" color={RED} lineHeight="1.1" fontFamily="'Georgia', serif">
          {church.name || "Church Name"}
        </Text>
        {church.address && (
          <Text fontSize="13px" color={BROWN} fontWeight="500" mt={1} fontFamily="'Georgia', serif">
            {church.address}
          </Text>
        )}
      </Box>
    </Flex>

    <ChurchDivider />

    <Box textAlign="center" my="10px" position="relative">
      <RibbonTitle>{title}</RibbonTitle>
    </Box>

    {subtitle && (
      <Text textAlign="center" fontSize="15px" fontWeight="700" color={RED} mb={4} fontFamily="'Georgia', serif">
        {subtitle}
      </Text>
    )}
  </Box>
);

const SheetFooter = () => (
  <Box className="print-footer-block" mt={6} mb={2} textAlign="center" fontFamily="'Georgia', serif">
    <ChurchDivider />
    <Text fontSize="11px" color={BROWN} fontStyle="italic" letterSpacing="0.5px">
      "For where two or three are gathered in my name, there am I among them." — Matthew 18:20
    </Text>
    <Text fontSize="9px" color={RED_TABLE} mt={2} textTransform="uppercase" letterSpacing="1px" fontWeight="bold">
      Official Document • Malankara Orthodox Syrian Church
    </Text>
  </Box>
);

// ============================================================
// PRINT-ONLY COPY
// ============================================================
const PrintSheet = ({ church, title, subtitle, variant, children }) => {
  // "voucher" and "certificate" are both bare (no header / footer / frame)
  const isVoucher = variant === "voucher" || variant === "certificate";

  return createPortal(
    <div id="church-print-root" style={{ background: isVoucher ? "#fff" : CREAM }}>
      {!isVoucher && (
        <div className="print-frame">
          <div className="print-frame-inner" />
          <div className="print-corner" style={{ top: -6, left: -6 }}><CornerFlourish /></div>
          <div className="print-corner" style={{ top: -6, right: -6 }}><CornerFlourish flip="x" /></div>
          <div className="print-corner" style={{ bottom: -6, left: -6 }}><CornerFlourish flip="y" /></div>
          <div className="print-corner" style={{ bottom: -6, right: -6 }}><CornerFlourish flip="xy" /></div>
        </div>
      )}

      <div className="print-content-wrapper">
        {/*
          Wrapper table: browsers repeat <thead> and <tfoot> on EVERY printed page,
          so the spacers keep content clear of the fixed frame on all pages
          (not just the first and last).
        */}
        <table className="print-wrapper">
          <thead>
            <tr><td><div className="print-top-spacer" /></td></tr>
          </thead>
          <tfoot>
            <tr><td><div className="print-bottom-spacer" /></td></tr>
          </tfoot>
          <tbody>
            <tr>
              <td>
                <div className="print-body">
                  {!isVoucher && <SheetHeader church={church} title={title} subtitle={subtitle} />}
                  {children}
                  {!isVoucher && <SheetFooter />}
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>,
    document.body
  );
};


// ============================================================
// PDF HELPERS
// ============================================================
const PX_PER_MM = 96 / 25.4;
// These match the Print layout (.print-body padding 0 12mm, spacers 14mm)
// so the downloaded PDF wraps text and breaks pages like Print does.
const PDF_SIDE_MM = 12;   // left/right content margin (inside frame)
const PDF_TOP_MM = 14;    // top content margin (inside frame)
const PDF_BOTTOM_MM = 14; // bottom content margin (inside frame)
const CORNER_MM = 18.5;

// Renders the corner flourish to a transparent PNG so it can be stamped on every PDF page
const cornerDataUrl = (flip) =>
  new Promise((resolve) => {
    const t =
      flip === "xy" ? "translate(90,90) scale(-1,-1)" :
      flip === "x" ? "translate(90,0) scale(-1,1)" :
      flip === "y" ? "translate(0,90) scale(1,-1)" : "";
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="270" height="270" viewBox="0 0 90 90"><g transform="${t}"><g stroke="${RED}" stroke-width="1.6" fill="none" stroke-linecap="round"><path d="M6 40 Q6 18 18 12 Q30 6 40 14 Q48 22 36 30 Q26 34 26 24 Q26 16 34 16"/><path d="M14 6 Q38 6 40 26"/><path d="M6 20 Q20 20 22 34"/><path d="M46 12 Q52 8 54 14 Q50 18 46 16 Z" fill="${RED}" stroke="none"/><path d="M12 46 Q8 52 14 54 Q18 50 16 46 Z" fill="${RED}" stroke="none"/><circle cx="34" cy="10" r="1.8" fill="${RED}" stroke="none"/><circle cx="10" cy="34" r="1.8" fill="${RED}" stroke="none"/><path d="M22 22 Q30 22 30 30 Q30 38 22 38"/></g></g></svg>`;
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = 270;
      c.height = 270;
      c.getContext("2d").drawImage(img, 0, 0, 270, 270);
      resolve(c.toDataURL("image/png"));
    };
    img.onerror = () => resolve(null);
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  });

const hexToRgb = (hex) => {
  const n = parseInt(hex.replace("#", ""), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};

// ============================================================
// MAIN COMPONENT
// variant: "ornate" (default) | "voucher" | "certificate"
//   certificate = bare sheet, no padding — for self-contained
//   certificates that already have their own header and frame.
// ============================================================
const ChurchPrintModal = ({
  isOpen,
  onClose,
  title,
  church = {},
  subtitle,
  children,
  pdfFileName = "report.pdf",
  defaultOrientation = "portrait",
  variant = "ornate",
  // "canvas" = one-click PDF file download, laid out to match Print (default)
  // "print"  = Download PDF opens the browser print dialog (Save as PDF)
  pdfMode = "canvas",
}) => {
  // Vouchers are always landscape (no Portrait option)
  const startOrientation = variant === "voucher" ? "landscape" : defaultOrientation;
  const [orientation, setOrientation] = useState(startOrientation);
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const printRef = useRef(null);
  const contentRef = useRef(null);

  useEffect(() => {
    if (isOpen) setOrientation(startOrientation);
  }, [isOpen, startOrientation]);

  const isCertificate = variant === "certificate";
  const isVoucher = variant === "voucher" || isCertificate;

  const handlePrint = () => window.print();

  // Voucher / certificate: single page, simple capture
  const downloadVoucherPdf = async () => {
    if (!printRef.current) return;
    const clone = printRef.current.cloneNode(true);
    clone.style.width = orientation === "portrait" ? "210mm" : "297mm";
    clone.style.height = "auto";

    const wrapper = document.createElement("div");
    wrapper.style.position = "fixed";
    wrapper.style.left = "-9999px";
    wrapper.style.top = "0";
    wrapper.appendChild(clone);
    document.body.appendChild(wrapper);

    const canvas = await html2canvas(clone, { scale: 2, useCORS: true, backgroundColor: "#ffffff", logging: false });
    document.body.removeChild(wrapper);

    const imgData = canvas.toDataURL("image/jpeg", 0.98);
    const pdf = new jsPDF(orientation, "mm", "a4");
    const pdfWidth = pdf.internal.pageSize.getWidth();
    const pdfHeight = pdf.internal.pageSize.getHeight();
    const imgHeight = canvas.height * (pdfWidth / canvas.width);

    let heightLeft = imgHeight;
    let position = 0;
    pdf.addImage(imgData, "JPEG", 0, position, pdfWidth, imgHeight);
    heightLeft -= pdfHeight;
    while (heightLeft > 1) {
      position = heightLeft - imgHeight;
      pdf.addPage();
      pdf.addImage(imgData, "JPEG", 0, position, pdfWidth, imgHeight);
      heightLeft -= pdfHeight;
    }
    pdf.save(pdfFileName);
  };

  // Ornate: paginate at row boundaries, redraw frame + corners + margins on EVERY page
  const downloadOrnatePdf = async () => {
    if (!contentRef.current) return;

    const pdf = new jsPDF(orientation, "mm", "a4");
    const pageW = pdf.internal.pageSize.getWidth();
    const pageH = pdf.internal.pageSize.getHeight();
    const contentWmm = pageW - PDF_SIDE_MM * 2;
    const contentHmm = pageH - PDF_TOP_MM - PDF_BOTTOM_MM;
    const pagePx = contentHmm * PX_PER_MM;

    // Clone ONLY the content (header + body + footer), without the frame
    const clone = contentRef.current.cloneNode(true);
    Object.assign(clone.style, {
      width: `${contentWmm}mm`,
      height: "auto",
      minHeight: "0",
      flex: "none",
      background: CREAM,
      fontFamily: "'Georgia', 'Times New Roman', serif",
      color: RED,
    });

    const wrapper = document.createElement("div");
    wrapper.style.position = "fixed";
    wrapper.style.left = "-9999px";
    wrapper.style.top = "0";
    wrapper.appendChild(clone);
    document.body.appendChild(wrapper);

    try {
      if (document.fonts?.ready) await document.fonts.ready;

      // Collect safe break points (bottom edge of every row / block), in CSS px
      const cloneRect = clone.getBoundingClientRect();
      const totalPx = cloneRect.height;
      const rel = (n) => n - cloneRect.top;
      // Rows can be <tr> OR div/grid rows: any element whose children are
      // stacked vertically contributes each child's bottom edge as a safe break.
      const stackedBreaks = [];
      [clone, ...Array.from(clone.querySelectorAll("*"))].forEach((el) => {
        const kids = Array.from(el.children).filter(
          (c) => c.getBoundingClientRect().height > 2
        );
        if (kids.length < 2) return;
        const rects = kids.map((c) => c.getBoundingClientRect());
        const stacked = rects.every(
          (r, i) => i === 0 || r.top >= rects[i - 1].bottom - 1
        );
        if (stacked) rects.forEach((r) => stackedBreaks.push(rel(r.bottom)));
      });

      const breaks = [
        ...stackedBreaks,
        // after every table row
        ...Array.from(clone.querySelectorAll("tr")).map((el) => rel(el.getBoundingClientRect().bottom)),
        // before the footer block (never cut inside it)
        ...Array.from(clone.querySelectorAll(".print-footer-block")).map((el) => rel(el.getBoundingClientRect().top)),
        // after the sheet header
        ...(clone.children[0] ? [rel(clone.children[0].getBoundingClientRect().bottom)] : []),
      ]
        .filter((b) => b > 1 && b < totalPx - 1)
        .sort((a, b) => a - b);

      const canvas = await html2canvas(clone, {
        scale: 2,
        useCORS: true,
        backgroundColor: CREAM,
        logging: false,
      });
      const k = canvas.height / totalPx; // canvas px per CSS px

      // Work out page slices
      const slices = [];
      let start = 0;
      let guard = 0;
      while (start < totalPx - 1 && guard++ < 200) {
        const limit = start + pagePx;
        let end;
        if (totalPx <= limit + 0.5) {
          end = totalPx;
        } else {
          let best = -1;
          for (let i = breaks.length - 1; i >= 0; i--) {
            if (breaks[i] <= limit + 0.5 && breaks[i] > start + 20) {
              best = breaks[i];
              break;
            }
          }
          end = best > 0 ? best : limit; // fallback: hard cut
        }
        slices.push([start, end]);
        start = end;
      }

      // Never leave the last page "thin" (e.g. only the Matthew 18:20 footer):
      // pull earlier rows onto it so the footer always sits under real content.
      const minLastPx = 60 * PX_PER_MM;
      let pulls = 0;
      while (slices.length > 1 && pulls++ < 6) {
        const last = slices[slices.length - 1];
        if (last[1] - last[0] >= minLastPx) break;
        const prev = slices[slices.length - 2];
        const cand = [...breaks].reverse().find((b) => b < last[0] - 1 && b > prev[0] + 30);
        if (cand === undefined || last[1] - cand > pagePx) break;
        prev[1] = cand;
        last[0] = cand;
      }

      const [fr, fg, fb] = hexToRgb(CREAM);
      const [rr, rg, rb] = hexToRgb(RED_FRAME);
      const corners = await Promise.all([
        cornerDataUrl(""), cornerDataUrl("x"), cornerDataUrl("y"), cornerDataUrl("xy"),
      ]);

      slices.forEach(([s0, e0], idx) => {
        if (idx > 0) pdf.addPage();

        // page background
        pdf.setFillColor(fr, fg, fb);
        pdf.rect(0, 0, pageW, pageH, "F");

        // double frame
        pdf.setDrawColor(rr, rg, rb);
        pdf.setLineWidth(0.4);
        pdf.rect(4, 4, pageW - 8, pageH - 8);
        pdf.setLineWidth(0.26);
        pdf.rect(5.4, 5.4, pageW - 10.8, pageH - 10.8);

        // content slice
        const sy = Math.round(s0 * k);
        const sh = Math.max(1, Math.min(canvas.height - sy, Math.round((e0 - s0) * k)));
        const sliceCanvas = document.createElement("canvas");
        sliceCanvas.width = canvas.width;
        sliceCanvas.height = sh;
        const ctx = sliceCanvas.getContext("2d");
        ctx.fillStyle = CREAM;
        ctx.fillRect(0, 0, sliceCanvas.width, sh);
        ctx.drawImage(canvas, 0, sy, canvas.width, sh, 0, 0, canvas.width, sh);

        pdf.addImage(
          sliceCanvas.toDataURL("image/jpeg", 0.98),
          "JPEG",
          PDF_SIDE_MM,
          PDF_TOP_MM,
          contentWmm,
          (e0 - s0) / PX_PER_MM
        );

        // corner flourishes (on top of frame, every page)
        const o = 2.4;
        const far = (n) => n - o - CORNER_MM;
        if (corners[0]) pdf.addImage(corners[0], "PNG", o, o, CORNER_MM, CORNER_MM);
        if (corners[1]) pdf.addImage(corners[1], "PNG", far(pageW), o, CORNER_MM, CORNER_MM);
        if (corners[2]) pdf.addImage(corners[2], "PNG", o, far(pageH), CORNER_MM, CORNER_MM);
        if (corners[3]) pdf.addImage(corners[3], "PNG", far(pageW), far(pageH), CORNER_MM, CORNER_MM);
      });

      pdf.save(pdfFileName);
    } finally {
      if (wrapper.parentNode) wrapper.parentNode.removeChild(wrapper);
    }
  };

  const handleDownloadPdf = async () => {
    if (pdfMode === "print") {
      // Same renderer as Print, so the saved PDF matches the print design exactly.
      // Pick "Save as PDF" in the dialog; the title becomes the suggested file name.
      const prevTitle = document.title;
      document.title = pdfFileName.replace(/\.pdf$/i, "");
      const restore = () => {
        document.title = prevTitle;
        window.removeEventListener("afterprint", restore);
      };
      window.addEventListener("afterprint", restore);
      window.print();
      return;
    }

    try {
      setIsGeneratingPdf(true);
      if (isVoucher) await downloadVoucherPdf();
      else await downloadOrnatePdf();
    } catch (err) {
      console.error("PDF generation failed", err);
      alert("Failed to generate PDF. Please use the Print button and save as PDF instead.");
    } finally {
      setIsGeneratingPdf(false);
    }
  };

  return (
    <Dialog.Root open={isOpen} onOpenChange={(e) => !e.open && onClose()} size="full">
      <Portal>
        <Dialog.Backdrop bg="rgba(0,0,0,0.8)" />
        <Dialog.Positioner>
          <Dialog.Content bg="transparent" boxShadow="none" maxW="100%" m={0} h="100vh" display="flex" flexDirection="column">

            {/* TOP CONTROLS */}
            <Flex bg="white" p={3} justify="space-between" align="center" boxShadow="md" position="sticky" top={0} zIndex={10} flexShrink={0}>
              <Button variant="outline" size="sm" onClick={onClose}><LuX style={{ marginRight: "6px" }} /> Close</Button>

              {/* Orientation toggle is hidden for certificates (always portrait) */}
              {!isCertificate ? (
                <HStack>
                  {/* Vouchers have no Portrait option */}
                  {variant !== "voucher" && (
                    <Button size="sm" variant={orientation === "portrait" ? "solid" : "outline"} bg={orientation === "portrait" ? PRIMARY_RED : "white"} color={orientation === "portrait" ? "white" : PRIMARY_RED} borderColor={PRIMARY_RED} onClick={() => setOrientation("portrait")}>Portrait</Button>
                  )}
                  <Button size="sm" variant={orientation === "landscape" ? "solid" : "outline"} bg={orientation === "landscape" ? PRIMARY_RED : "white"} color={orientation === "landscape" ? "white" : PRIMARY_RED} borderColor={PRIMARY_RED} onClick={() => setOrientation("landscape")}>Landscape</Button>
                </HStack>
              ) : (
                <Box />
              )}

              <HStack>
                <Button size="sm" variant="outline" onClick={handleDownloadPdf} loading={isGeneratingPdf}><LuDownload style={{ marginRight: "6px" }} /> Download PDF</Button>
                <Button size="sm" bg={PRIMARY_RED} color="white" onClick={handlePrint} _hover={{ bg: DARK_RED }}><LuPrinter style={{ marginRight: "6px" }} /> Print</Button>
              </HStack>
            </Flex>

            {/* PAPER PREVIEW (screen only) */}
            <Box
              p={{ base: 2, md: 8 }}
              bg="#525659"
              display="flex"
              justifyContent="center"
              alignItems="flex-start"
              overflowY="auto"
              flex="1"
              minH="0"
            >
              <Box
                ref={printRef}
                bg={isVoucher ? "#ffffff" : CREAM}
                p={isVoucher ? "0" : "4mm"}
                fontFamily="'Georgia', 'Times New Roman', serif"
                color={RED}
                style={{
                  width: orientation === "portrait" ? "210mm" : "297mm",
                  minHeight: orientation === "portrait" ? "297mm" : "210mm",
                  margin: "0 auto",
                  transition: "width 0.3s ease",
                  flexShrink: 0,
                  display: "flex",
                  flexDirection: "column",
                }}
              >
                {isVoucher ? (
                  <Box flex="1" display="flex" alignItems="center" justifyContent="center" p={isCertificate ? 0 : 6}>
                    {children}
                  </Box>
                ) : (
                  <Box position="relative" border={`1.5px solid ${RED_FRAME}`} p="14px" bg={CREAM} display="flex" flexDirection="column" flex="1">
                    <Box position="absolute" top="5px" left="5px" right="5px" bottom="5px" border={`1px solid ${RED_FRAME}`} pointerEvents="none" />

                    <Box position="absolute" top="-6px" left="-6px" zIndex={5}><CornerFlourish /></Box>
                    <Box position="absolute" top="-6px" right="-6px" zIndex={5}><CornerFlourish flip="x" /></Box>
                    <Box position="absolute" bottom="-6px" left="-6px" zIndex={5}><CornerFlourish flip="y" /></Box>
                    <Box position="absolute" bottom="-6px" right="-6px" zIndex={5}><CornerFlourish flip="xy" /></Box>

                    <Box ref={contentRef} display="flex" flexDirection="column" flex="1">
                      <SheetHeader church={church} title={title} subtitle={subtitle} />

                      <Box position="relative" zIndex={2} flex="1">
                        {children}
                      </Box>

                      <SheetFooter />
                    </Box>
                  </Box>
                )}
              </Box>
            </Box>

          </Dialog.Content>
        </Dialog.Positioner>
      </Portal>

      {/* Real print output lives outside the dialog */}
      {isOpen && (
        <PrintSheet church={church} title={title} subtitle={subtitle} variant={variant}>
          {children}
        </PrintSheet>
      )}

      <style>{`
        @page { size: A4 ${orientation}; margin: 0; }

        #church-print-root { display: none; }

        @media print {
          html, body {
            margin: 0 !important;
            padding: 0 !important;
            height: auto !important;
            overflow: visible !important;
            background: ${isVoucher ? "#ffffff" : CREAM} !important;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
          }

          body > *:not(#church-print-root) { display: none !important; }
          #church-print-root { display: block !important; width: 100%; }

          /* FORCE PAGE BREAKS (inner report tables) */
          table {
            page-break-inside: auto;
            width: 100%;
            table-layout: fixed; /* CRITICAL: Prevents columns from shifting */
          }
          thead {
            display: table-header-group;
          }
          tfoot {
            display: table-footer-group;
          }
          tr {
            page-break-inside: avoid !important;
            page-break-after: auto;
            break-inside: avoid !important;
          }
          td, th {
            page-break-inside: avoid !important;
            break-inside: avoid !important;
          }

          /* ---- WRAPPER TABLE: repeats spacers on every page ---- */
          table.print-wrapper {
            width: 100%;
            table-layout: auto;
            border-collapse: collapse;
          }
          table.print-wrapper > thead { display: table-header-group; }
          table.print-wrapper > tfoot { display: table-footer-group; }
          table.print-wrapper > thead > tr > td,
          table.print-wrapper > tfoot > tr > td,
          table.print-wrapper > tbody > tr > td {
            padding: 0;
            border: none;
          }
          /* Let the single big body row split across pages */
          table.print-wrapper > tbody > tr,
          table.print-wrapper > tbody > tr > td {
            break-inside: auto !important;
            page-break-inside: auto !important;
          }
          /* Keep the spacer rows themselves intact */
          table.print-wrapper > thead > tr,
          table.print-wrapper > tfoot > tr {
            break-inside: avoid !important;
          }

          .print-footer-block, .sub-total-row, .grand-total-row {
            break-inside: avoid !important;
            page-break-inside: avoid !important;
          }

          ${!isVoucher ? `
            .print-frame {
              position: fixed;
              top: 4mm; left: 4mm; right: 4mm; bottom: 4mm;
              border: 1.5px solid ${RED_FRAME};
              pointer-events: none;
              z-index: 99;
            }
            .print-frame-inner {
              position: absolute;
              top: 5px; left: 5px; right: 5px; bottom: 5px;
              border: 1px solid ${RED_FRAME};
            }
            .print-corner { position: absolute; line-height: 0; }
            .print-top-spacer { height: 14mm; }
            .print-bottom-spacer { height: 14mm; }
            .print-body { padding: 0 12mm !important; }
          ` : `
            .print-top-spacer { height: ${isCertificate ? 0 : 10}mm; }
            .print-bottom-spacer { height: ${isCertificate ? 0 : 10}mm; }
            .print-body { padding: 0 ${isCertificate ? 0 : 10}mm !important; }
          `}

          .print-content-wrapper { width: 100%; }
        }
      `}</style>
    </Dialog.Root>
  );
};

export default ChurchPrintModal;