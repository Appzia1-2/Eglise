// src/pages/DeathRegisterPrintModal.jsx

import React, { useEffect, useRef, useState } from "react";

import {
  Box,
  Button,
  HStack,
  Text,
  Dialog,
  NativeSelect,
} from "@chakra-ui/react";

import { LuFileDown, LuPrinter } from "react-icons/lu";

import html2pdf from "html2pdf.js";
import { getMyChurch } from "../api/registryServices";

// ============================================================
// CONFIG
// ============================================================

// Same crest image used by the Baptism / Marriage certificates (in /public).
const LOGO_PATH = "/malankara-logo.png";

const FONT_LINK =
  "https://fonts.googleapis.com/css2?family=UnifrakturCook:wght@700&family=UnifrakturMaguntia&display=swap";

const PAGE_SIZES = {
  A4: { w: 210, h: 297 },
  Letter: { w: 215.9, h: 279.4 },
  Legal: { w: 215.9, h: 355.6 },
};

// ============================================================
// COLORS
// ============================================================

const PRIMARY_RED = "#B40000";
const DARK_RED = "#8F0000";
const GOLD = "#C99A38";
const MAROON = "#4A1111";
const TABLE_BORDER = "#BFAEA3";
const PAPER = "#FFF9EE";

// ============================================================
// ORNAMENT TILES (SVG data-URIs for the scroll border)
// ============================================================

const svgUri = (svg) => `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;

const ORN_H = svgUri(
  `<svg xmlns='http://www.w3.org/2000/svg' width='34' height='12' viewBox='0 0 34 12'>
    <path d='M0 6 C4 0,9 0,11 6 S19 12,23 6 S30 0,34 6' fill='none' stroke='#C0392B' stroke-width='1.2'/>
    <path d='M0 6 C4 11,9 11,11 6 S19 1,23 6 S30 11,34 6' fill='none' stroke='#E0A090' stroke-width='0.8'/>
    <circle cx='11' cy='6' r='1.5' fill='${GOLD}'/>
    <circle cx='28' cy='6' r='1.5' fill='${GOLD}'/>
  </svg>`
);

const ORN_V = svgUri(
  `<svg xmlns='http://www.w3.org/2000/svg' width='12' height='34' viewBox='0 0 12 34'>
    <path d='M6 0 C0 4,0 9,6 11 S12 19,6 23 S0 30,6 34' fill='none' stroke='#C0392B' stroke-width='1.2'/>
    <path d='M6 0 C11 4,11 9,6 11 S1 19,6 23 S11 30,6 34' fill='none' stroke='#E0A090' stroke-width='0.8'/>
    <circle cx='6' cy='11' r='1.5' fill='${GOLD}'/>
    <circle cx='6' cy='28' r='1.5' fill='${GOLD}'/>
  </svg>`
);

// ============================================================
// CERTIFICATE STYLES
// ============================================================

const BLACKLETTER = `"UnifrakturCook", "UnifrakturMaguntia", "Old English Text MT", "Lucida Blackletter", Georgia, serif`;

const CERTIFICATE_STYLES = `
  * { box-sizing: border-box; }

  .certificate-page {
    width: var(--page-w);
    height: var(--page-h);
    position: relative;
    overflow: hidden;
    margin: 0 auto;
    background:
      radial-gradient(circle at 50% 45%, rgba(255,255,255,0.7), transparent 60%),
      ${PAPER};
    color: #1a1a1a;
    font-family: Georgia, "Times New Roman", serif;
  }

  /* ---------- FRAME ---------- */
  .orn { position: absolute; z-index: 20; pointer-events: none; }
  .orn-top, .orn-bottom {
    left: 4.5mm; right: 4.5mm; height: 12px;
    background-image: ${ORN_H};
    background-repeat: repeat-x;
    background-position: center;
  }
  .orn-top { top: 4.5mm; }
  .orn-bottom { bottom: 4.5mm; }
  .orn-left, .orn-right {
    top: 4.5mm; bottom: 4.5mm; width: 12px;
    background-image: ${ORN_V};
    background-repeat: repeat-y;
    background-position: center;
  }
  .orn-left { left: 4.5mm; }
  .orn-right { right: 4.5mm; }

  .frame-thin {
    position: absolute;
    top: 8.8mm; left: 8.8mm; right: 8.8mm; bottom: 8.8mm;
    border: 1px solid #D9786A;
    z-index: 19; pointer-events: none;
  }
  .frame-thick {
    position: absolute;
    top: 10.2mm; left: 10.2mm; right: 10.2mm; bottom: 10.2mm;
    border: 2.2px solid #B40000;
    z-index: 19; pointer-events: none;
  }

  /* ---------- HEADER ---------- */
  .header {
    position: relative; z-index: 10;
    margin: 0 16mm;
    padding-top: 15mm;
    display: grid;
    grid-template-columns: 40mm 1fr 13mm;
    align-items: center;
  }
  .logo-wrap { padding-left: 9mm; }
  .logo-img { width: 30mm; height: auto; display: block; }
  .church-heading { text-align: center; }
  .church-name {
    color: ${MAROON};
    font-family: ${BLACKLETTER};
    font-size: 38px;
    line-height: 1.02;
    font-weight: 700;
    white-space: nowrap;
  }

  /* ---------- TITLE BANNER ---------- */
  .title-area {
    position: relative; z-index: 10;
    margin-top: 3.5mm;
    display: flex; justify-content: center;
  }
  .banner-outer {
    width: 128mm; height: 14.5mm;
    background: ${GOLD};
    clip-path: polygon(0 50%, 2.2% 12%, 4% 0, 96% 0, 97.8% 12%, 100% 50%, 97.8% 88%, 96% 100%, 4% 100%, 2.2% 88%);
    display: flex; align-items: center; justify-content: center;
  }
  .banner-inner {
    width: calc(100% - 4px); height: calc(100% - 4px);
    background: linear-gradient(to bottom, #A80F1F, #7E0A16);
    clip-path: polygon(0 50%, 2.2% 12%, 4% 0, 96% 0, 97.8% 12%, 100% 50%, 97.8% 88%, 96% 100%, 4% 100%, 2.2% 88%);
    display: flex; align-items: center; justify-content: center;
    color: #fff;
  }
  .banner-text {
    font-family: ${BLACKLETTER};
    font-size: 29px;
    line-height: 1;
    font-weight: 700;
    white-space: nowrap;
    text-shadow: 0 1px 0 rgba(0,0,0,0.35);
  }

  /* ---------- WATERMARK ---------- */
  .watermark {
    position: absolute;
    left: 50%; top: 56%;
    transform: translate(-50%, -50%);
    width: 105mm;
    opacity: 0.07;
    z-index: 1; pointer-events: none;
  }
  .watermark img { width: 100%; display: block; }

  /* ---------- CONTENT ---------- */
  .content {
    position: relative; z-index: 5;
    margin: 5mm 16mm 0;
  }

  .top-block { display: flex; align-items: center; }
  .slno-side {
    width: 19mm; flex-shrink: 0;
    display: flex; align-items: center; justify-content: flex-start;
    padding-left: 2mm;
  }
  .regno-side {
    width: 16mm; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    position: relative; top: -3mm;
  }
  .slno-vert, .regno-vert {
    writing-mode: vertical-rl;
    transform: rotate(180deg);
    display: flex; gap: 6px;
    white-space: nowrap;
    font-size: 12px;
  }
  .top-block table { flex: 1; width: auto; }

  table.cert-table {
    width: 100%;
    border-collapse: collapse;
    table-layout: fixed;
    font-size: 14px;
  }
  table.cert-table td {
    border: 1px solid ${TABLE_BORDER};
    padding: 4px 8px;
    vertical-align: middle;
    height: 11mm;
    font-weight: 400;
    background: rgba(255, 253, 248, 0.35);
    word-wrap: break-word;
  }
  table.cert-table td.val { padding-left: 15px; }

  .gap { height: 4mm; }

  tr.name-row td { height: 12.5mm; }
  tr.age-row td { height: 13mm; }
  td.age-cell { text-align: center; padding: 4px 2px !important; }

  .dob-strip { display: flex; align-items: center; padding-left: 26px; }
  .dob-strip .box { display: inline-block; text-align: center; }
  .dob-strip .d, .dob-strip .m { width: 26px; }
  .dob-strip .y { width: 44px; }
  .dob-strip .sep { display: inline-block; width: 38px; text-align: center; }

  td.sex-cell { padding-left: 16px !important; }
  td.sex-cell .sex-val { margin-left: 22px; }

  tr.addr-row td { height: 32mm; }
  td.addr-val { white-space: pre-line; line-height: 1.5; }

  table.second-table td { height: 11mm; }
  table.second-table td.val { padding-left: 24px; }
  table.second-table tr.house-row td { height: 16mm; }
  table.second-table td.house-lbl { font-size: 13px; line-height: 1.3; }

  /* ---------- CERTIFICATION ---------- */
  .certificate-text {
    position: relative; z-index: 5;
    text-align: center;
    margin: 5mm 14mm 0;
    font-size: 14px;
    line-height: 1.5;
  }

  /* ---------- FOOTER ---------- */
  .footer {
    position: absolute;
    z-index: 5;
    left: 17mm; right: 16.5mm; bottom: 34mm;
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    align-items: end;
  }
  .footer-left { font-size: 13.5px; line-height: 1.25; }
  .footer-left .row { display: flex; align-items: baseline; margin-bottom: 6px; }
  .footer-left .k { width: 17.5mm; }
  .footer-left .v { font-size: 12px; }
  .footer-center { text-align: center; font-size: 12.5px; padding-bottom: 2px; }
  .footer-right { display: flex; justify-content: flex-end; }
  .sign-box {
    width: 58mm; text-align: center;
    border-top: 1px solid #444;
    padding-top: 6px;
    font-size: 12px;
  }

  @media print {
    html, body { margin: 0; padding: 0; background: white; }
    .certificate-page { margin: 0 !important; box-shadow: none !important; }
  }
`;

// ============================================================
// HELPERS
// ============================================================

const isNotEmpty = (value) => {
  if (value === null || value === undefined) return false;
  if (typeof value === "string") {
    const v = value.trim();
    if (v === "" || v.toLowerCase() === "null" || v.toLowerCase() === "undefined") {
      return false;
    }
  }
  return true;
};

const safe = (value, fallback = "N/A") => (isNotEmpty(value) ? value : fallback);

const getDateFormatted = (dateString) => {
  if (!dateString) return "N/A";
  try {
    const date = new Date(dateString);
    if (Number.isNaN(date.getTime())) return dateString;
    return date.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "long",
      year: "numeric",
    });
  } catch {
    return dateString;
  }
};

const getDobTriplet = (dateString) => {
  const blank = { dd: "--", mm: "--", yyyy: "----" };
  if (!dateString) return blank;
  try {
    const date = new Date(dateString);
    if (Number.isNaN(date.getTime())) return blank;
    return {
      dd: String(date.getDate()).padStart(2, "0"),
      mm: String(date.getMonth() + 1).padStart(2, "0"),
      yyyy: String(date.getFullYear()),
    };
  } catch {
    return blank;
  }
};

const getAge = (dob, refDate) => {
  if (!dob || !refDate) return "N/A";
  try {
    const b = new Date(dob);
    const r = new Date(refDate);
    if (Number.isNaN(b.getTime()) || Number.isNaN(r.getTime())) return "N/A";
    let age = r.getFullYear() - b.getFullYear();
    const m = r.getMonth() - b.getMonth();
    if (m < 0 || (m === 0 && r.getDate() < b.getDate())) age--;
    return age >= 0 ? age : "N/A";
  } catch {
    return "N/A";
  }
};

const FONT_LINK_ID = "death-cert-font-link";
const STYLE_ID = "death-cert-styles-ref";

// ============================================================
// COMPONENT
// ============================================================

const DeathRegisterPrintModal = ({ isOpen, onClose, death }) => {
  const printRef = useRef(null);

  const [paperSize, setPaperSize] = useState("A4");
  const [orientation, setOrientation] = useState("portrait");

  const [churchData, setChurchData] = useState({
    name: "",
    city: "",
    diocese: "",
  });

  const base = PAGE_SIZES[paperSize];
  const pageW = orientation === "portrait" ? base.w : base.h;
  const pageH = orientation === "portrait" ? base.h : base.w;

  const logoUrl =
    typeof window !== "undefined"
      ? new URL(LOGO_PATH, window.location.origin).href
      : LOGO_PATH;

  // ---------------- FETCH CHURCH ----------------
  useEffect(() => {
    if (!isOpen) return;

    const fetchChurchInfo = async () => {
      try {
        const res = await getMyChurch();
        const c = res?.data ?? res ?? {};
        setChurchData({
          name: c.name || "",
          city: c.city || "",
          diocese: c.diocese?.name || c.diocese_name || "",
        });
      } catch (err) {
        console.error("Failed to fetch church info for print:", err);
      }
    };

    fetchChurchInfo();
  }, [isOpen]);

  // ---------------- INJECT STYLES + FONT ----------------
  useEffect(() => {
    if (!isOpen) return;

    if (!document.getElementById(FONT_LINK_ID)) {
      const link = document.createElement("link");
      link.id = FONT_LINK_ID;
      link.rel = "stylesheet";
      link.href = FONT_LINK;
      document.head.appendChild(link);
    }

    let styleTag = document.getElementById(STYLE_ID);
    if (!styleTag) {
      styleTag = document.createElement("style");
      styleTag.id = STYLE_ID;
      styleTag.innerHTML = CERTIFICATE_STYLES;
      document.head.appendChild(styleTag);
    }

    return () => {
      document.getElementById(STYLE_ID)?.remove();
      document.getElementById(FONT_LINK_ID)?.remove();
    };
  }, [isOpen]);

  // ==========================================================
  // DERIVED DATA
  // NOTE: field names below are best guesses with fallbacks —
  // adjust to match your Death serializer if anything shows N/A.
  // ==========================================================

  const member = death?.member || death?.deceased_member || {};

  const baseName =
    safe(death?.name, null) ||
    safe(death?.deceased_name, null) ||
    safe(member?.name, "N/A");
  const title = safe(death?.title, null) || safe(member?.title, null);
  const deceasedName =
    title && baseName !== "N/A" && !String(baseName).startsWith(title)
      ? `${title} ${baseName}`
      : baseName;

  const dateOfDeath =
    death?.date_of_death || death?.death_date || death?.date || null;
  const dateOfFuneral =
    death?.date_of_funeral || death?.funeral_date || null;

  const dob = death?.dob || death?.date_of_birth || member?.dob || null;

  const age = isNotEmpty(death?.age)
    ? death.age
    : getAge(dob, dateOfDeath);

  const gender =
    safe(death?.gender, null) || safe(member?.gender, "N/A");

  const address =
    safe(death?.address, null) ||
    safe(death?.permanent_address, null) ||
    safe(member?.address, "N/A");

  const houseNo =
    safe(death?.house_number, null) ||
    safe(death?.house_no, null) ||
    safe(death?.family_code, null) ||
    safe(death?.family?.house_number, null) ||
    safe(member?.family?.house_number, null) ||
    safe(member?.house_number, "N/A");

  const chiefCelebrant =
    safe(death?.chief_celebrant, null) ||
    safe(death?.priest_name, null) ||
    safe(death?.vicar_name, null) ||
    safe(death?.minister_of_funeral, null) ||
    "N/A";

  const registerNumber = safe(death?.register_number);
  const slNo = safe(death?.id, "N/A");

  const churchName =
    safe(death?.church_name, null) ||
    safe(death?.church?.name, null) ||
    safe(churchData.name, "N/A");

  const churchCity =
    safe(death?.church_city, null) ||
    safe(death?.church?.city, null) ||
    safe(churchData.city, "N/A");

  const dioceseName =
    safe(death?.diocese_name, null) ||
    safe(death?.church?.diocese?.name, null) ||
    safe(churchData.diocese, "N/A");

  // Certificate issue date = today
  const issueDate = getDateFormatted(new Date().toISOString());

  // ==========================================================
  // PRINT
  // ==========================================================

  const handlePrint = () => {
    const element = printRef.current;
    if (!element) return;

    const printWindow = window.open("", "_blank", "width=1200,height=1000");
    if (!printWindow) {
      alert("Please allow pop-ups to print the certificate.");
      return;
    }

    const content = element.innerHTML;

    printWindow.document.write(`
      <!DOCTYPE html>
      <html>
        <head>
          <title>Death / Funeral Certificate</title>
          <meta charset="UTF-8">
          <link rel="stylesheet" href="${FONT_LINK}">
          <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            html, body {
              background: white;
              font-family: Georgia, "Times New Roman", serif;
              -webkit-print-color-adjust: exact;
              print-color-adjust: exact;
            }
            @page { size: ${pageW}mm ${pageH}mm; margin: 0; }
            ${CERTIFICATE_STYLES}
          </style>
        </head>
        <body>${content}</body>
      </html>
    `);

    printWindow.document.close();
    printWindow.focus();

    setTimeout(() => {
      printWindow.print();
      setTimeout(() => printWindow.close(), 300);
    }, 1000);
  };

  // ==========================================================
  // DOWNLOAD PDF
  // ==========================================================

  const handleDownloadPDF = async () => {
    const element = printRef.current;
    if (!element) return;

    const fileName = `Death-Certificate-${death?.id || "Record"}.pdf`;

    const options = {
      margin: 0,
      filename: fileName,
      image: { type: "jpeg", quality: 0.98 },
      html2canvas: {
        scale: 3,
        useCORS: true,
        backgroundColor: "#ffffff",
        logging: false,
        allowTaint: true,
        imageTimeout: 5000,
      },
      jsPDF: {
        orientation: orientation === "portrait" ? "p" : "l",
        unit: "mm",
        format: [Math.min(pageW, pageH), Math.max(pageW, pageH)],
        compress: true,
      },
      pagebreak: { mode: ["avoid-all", "css", "legacy"] },
    };

    try {
      if (document.fonts?.ready) await document.fonts.ready;
      await html2pdf().set(options).from(element).save();
    } catch (error) {
      console.error("PDF generation error:", error);
      alert("Failed to generate PDF. Please try again.");
    }
  };

  // ==========================================================
  // CERTIFICATE
  // ==========================================================

  const renderCertificate = () => {
    const dobT = getDobTriplet(dob);

    return (
      <div
        className="certificate-page"
        style={{ "--page-w": `${pageW}mm`, "--page-h": `${pageH}mm` }}
      >
        {/* ORNAMENTAL FRAME */}
        <div className="orn orn-top" />
        <div className="orn orn-bottom" />
        <div className="orn orn-left" />
        <div className="orn orn-right" />
        <div className="frame-thin" />
        <div className="frame-thick" />

        {/* WATERMARK */}
        <div className="watermark">
          <img src={logoUrl} alt="" crossOrigin="anonymous"
            onError={(e) => { e.currentTarget.style.display = "none"; }} />
        </div>

        {/* HEADER */}
        <div className="header">
          <div className="logo-wrap">
            <img className="logo-img" src={logoUrl} alt="Church crest"
              crossOrigin="anonymous"
              onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} />
          </div>
          <div className="church-heading">
            <div className="church-name">Malankara Orthodox</div>
            <div className="church-name">Syrian Church</div>
          </div>
          <div />
        </div>

        {/* TITLE */}
        <div className="title-area">
          <div className="banner-outer">
            <div className="banner-inner">
              <span className="banner-text">Death/Funeral Certificate</span>
            </div>
          </div>
        </div>

        {/* CONTENT */}
        <div className="content">
          {/* Sl. No. | Diocese / Parish | Reg. No. */}
          <div className="top-block">
            <div className="slno-side">
              <div className="slno-vert">
                <span>Sl. No.</span>
                <span>{slNo}</span>
              </div>
            </div>

            <table className="cert-table">
              <colgroup>
                <col style={{ width: "19%" }} />
                <col style={{ width: "81%" }} />
              </colgroup>
              <tbody>
                <tr>
                  <td>Diocese</td>
                  <td className="val">{dioceseName}</td>
                </tr>
                <tr>
                  <td>Parish</td>
                  <td className="val">{churchName}</td>
                </tr>
              </tbody>
            </table>

            <div className="regno-side">
              <div className="regno-vert">
                <span>Reg. No.</span>
                <span>{registerNumber}</span>
              </div>
            </div>
          </div>

          <div className="gap" />

          {/* MAIN DETAILS */}
          <table className="cert-table">
            <colgroup>
              <col style={{ width: "26.4%" }} />
              <col style={{ width: "10.9%" }} />
              <col style={{ width: "41.3%" }} />
              <col style={{ width: "21.4%" }} />
            </colgroup>
            <tbody>
              <tr className="name-row">
                <td>Name</td>
                <td className="val" colSpan={3}>{deceasedName}</td>
              </tr>

              <tr className="age-row">
                <td>Age, Date of Birth</td>
                <td className="age-cell">{age}</td>
                <td>
                  <div className="dob-strip">
                    <span className="box d">{dobT.dd}</span>
                    <span className="sep">:</span>
                    <span className="box m">{dobT.mm}</span>
                    <span className="sep">:</span>
                    <span className="box y">{dobT.yyyy}</span>
                  </div>
                </td>
                <td className="sex-cell">
                  Sex :<span className="sex-val">{gender}</span>
                </td>
              </tr>

              <tr className="addr-row">
                <td>Address</td>
                <td className="val addr-val" colSpan={3}>{address}</td>
              </tr>
            </tbody>
          </table>

          <table className="cert-table second-table">
            <colgroup>
              <col style={{ width: "28.4%" }} />
              <col style={{ width: "71.6%" }} />
            </colgroup>
            <tbody>
              <tr className="house-row">
                <td className="house-lbl">
                  House No. in the Church Register
                </td>
                <td className="val">{houseNo}</td>
              </tr>
              <tr>
                <td>Date of Death</td>
                <td className="val">{getDateFormatted(dateOfDeath)}</td>
              </tr>
              <tr>
                <td>Date of Funeral</td>
                <td className="val">{getDateFormatted(dateOfFuneral)}</td>
              </tr>
              <tr>
                <td>Chief Celebrant</td>
                <td className="val">{chiefCelebrant}</td>
              </tr>
            </tbody>
          </table>
        </div>

        {/* CERTIFICATION */}
        <div className="certificate-text">
          I do hereby certify that the above is a true copy of an entry in the
          <br />
          Funeral Register maintained at this Parish.
        </div>

        {/* FOOTER */}
        <div className="footer">
          <div className="footer-left">
            <div className="row">
              <span className="k">Place :</span>
              <span className="v">{churchCity !== "N/A" ? churchCity : "N/A"}</span>
            </div>
            <div className="row">
              <span className="k">Date :</span>
              <span className="v">{issueDate}</span>
            </div>
          </div>

          <div className="footer-center">SEAL</div>

          <div className="footer-right">
            <div className="sign-box">Name and Signature of Vicar</div>
          </div>
        </div>
      </div>
    );
  };

  // ==========================================================
  // MODAL (Chakra v3)
  // ==========================================================

  const selectFieldProps = {
    h: "38px",
    fontSize: "13px",
    bg: "#FFFFFF",
    borderColor: "#D5D5D5",
    color: "#182338",
  };

  return (
    <Dialog.Root
      open={isOpen}
      onOpenChange={(details) => {
        if (!details.open) onClose();
      }}
      size="full"
      placement="center"
    >
      <Dialog.Backdrop />
      <Dialog.Positioner>
        <Dialog.Content
          maxW="100vw"
          maxH="100vh"
          h="100vh"
          m={0}
          borderRadius="0"
          overflow="hidden"
          bg="#EDEDED"
        >
          {/* TOOLBAR */}
          <Box
            h="60px"
            bg="#FFFFFF"
            borderBottom="1px solid #E5E5E5"
            px={{ base: 4, md: 8 }}
            display="flex"
            alignItems="center"
            justifyContent="space-between"
            flexShrink={0}
          >
            <Text
              fontSize={{ base: "17px", md: "20px" }}
              fontWeight="700"
              color="#182338"
            >
              Print Preview
            </Text>

            <HStack gap={{ base: 2, md: 3 }}>
              <NativeSelect.Root size="sm" w={{ base: "88px", md: "108px" }}>
                <NativeSelect.Field
                  value={paperSize}
                  onChange={(e) => setPaperSize(e.target.value)}
                  {...selectFieldProps}
                >
                  {Object.keys(PAGE_SIZES).map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </NativeSelect.Field>
                <NativeSelect.Indicator />
              </NativeSelect.Root>

              <NativeSelect.Root size="sm" w={{ base: "100px", md: "130px" }}>
                <NativeSelect.Field
                  value={orientation}
                  onChange={(e) => setOrientation(e.target.value)}
                  {...selectFieldProps}
                >
                  <option value="portrait">Portrait</option>
                  <option value="landscape">Landscape</option>
                </NativeSelect.Field>
                <NativeSelect.Indicator />
              </NativeSelect.Root>

              <Button
                h="38px"
                minW={{ base: "70px", md: "94px" }}
                variant="outline"
                borderColor="#263B73"
                color="#182A5A"
                bg="#FFFFFF"
                fontSize="13px"
                onClick={onClose}
              >
                Close
              </Button>

              <Button
                h="38px"
                px={5}
                variant="outline"
                borderColor="#E32626"
                color="#E32626"
                bg="#FFFFFF"
                fontSize="13px"
                fontWeight="600"
                onClick={handleDownloadPDF}
              >
                <LuFileDown size={17} />
                <Box ml="7px">Download PDF</Box>
              </Button>

              <Button
                h="38px"
                px={8}
                bg={PRIMARY_RED}
                color="#FFFFFF"
                fontSize="13px"
                fontWeight="600"
                onClick={handlePrint}
                _hover={{ bg: DARK_RED }}
              >
                <LuPrinter size={17} />
                <Box ml="7px">Print</Box>
              </Button>
            </HStack>
          </Box>

          {/* PREVIEW */}
          <Box
            flex="1"
            overflow="auto"
            bg="#EDEDED"
            display="flex"
            justifyContent="center"
            alignItems="flex-start"
            p={{ base: 3, md: 2 }}
          >
            <Box
              ref={printRef}
              flexShrink={0}
              bg="#FFFFFF"
              boxShadow="0 3px 15px rgba(0,0,0,0.25)"
            >
              {renderCertificate()}
            </Box>
          </Box>
        </Dialog.Content>
      </Dialog.Positioner>
    </Dialog.Root>
  );
};

export default DeathRegisterPrintModal;