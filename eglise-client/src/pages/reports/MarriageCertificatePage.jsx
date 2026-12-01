// src/pages/reports/MarriageCertificatePage.jsx

import React, { useEffect, useState } from "react";
import { Box, Button, Flex, HStack, Text } from "@chakra-ui/react";
import { LuFileDown, LuPrinter } from "react-icons/lu";

import CertificateShell from "./CertificateShell";
import { pick } from "./reportConfig";
import { getMyChurch } from "../../api/registryServices";

// ============================================================
// CONFIG
// ============================================================

// Crest image in /public (same file for all certificates).
const LOGO_PATH = "/malankara-logo.png";

const FONT_IMPORT =
  "@import url('https://fonts.googleapis.com/css2?family=UnifrakturCook:wght@700&family=UnifrakturMaguntia&display=swap');";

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

const BLACKLETTER = `"UnifrakturCook","UnifrakturMaguntia","Old English Text MT","Lucida Blackletter",Georgia,serif`;

// ============================================================
// STYLES (scoped with .mc- prefix so nothing leaks)
// ============================================================

const CERTIFICATE_STYLES = `
  ${FONT_IMPORT}

  .mc-page{
    width:210mm;height:297mm;min-height:297mm;position:relative;overflow:hidden;
    margin:0 auto;box-sizing:border-box;color:#1a1a1a;
    background:radial-gradient(circle at 50% 45%,rgba(255,255,255,.7),transparent 60%),${PAPER};
    font-family:Georgia,"Times New Roman",serif;
  }
  .mc-page *{box-sizing:border-box;}

  /* ---------- FRAME ---------- */
  .mc-orn{position:absolute;z-index:20;pointer-events:none;}
  .mc-orn-top,.mc-orn-bottom{left:4.5mm;right:4.5mm;height:12px;background-image:${ORN_H};
    background-repeat:repeat-x;background-position:center;}
  .mc-orn-top{top:4.5mm;} .mc-orn-bottom{bottom:4.5mm;}
  .mc-orn-left,.mc-orn-right{top:4.5mm;bottom:4.5mm;width:12px;background-image:${ORN_V};
    background-repeat:repeat-y;background-position:center;}
  .mc-orn-left{left:4.5mm;} .mc-orn-right{right:4.5mm;}
  .mc-frame-thin{position:absolute;inset:8.8mm;border:1px solid #D9786A;z-index:19;pointer-events:none;}
  .mc-frame-thick{position:absolute;inset:10.2mm;border:2.2px solid #B40000;z-index:19;pointer-events:none;}

  /* ---------- HEADER ---------- */
  .mc-header{position:relative;z-index:10;margin:0 16mm;padding-top:15mm;
    display:grid;grid-template-columns:38mm 1fr 26mm;align-items:center;}
  .mc-logo-wrap{padding-left:13mm;}
  .mc-logo-img{width:26mm;height:auto;display:block;}
  .mc-church{text-align:center;}
  .mc-church-name{color:${MAROON};font-family:${BLACKLETTER};font-size:36px;line-height:1.02;
    font-weight:700;white-space:nowrap;}

  /* ---------- BANNER ---------- */
  .mc-title-area{position:relative;z-index:10;margin-top:2.5mm;display:flex;justify-content:center;}
  .mc-banner-outer,.mc-banner-inner{
    clip-path:polygon(0 50%,2.4% 12%,4.4% 0,95.6% 0,97.6% 12%,100% 50%,97.6% 88%,95.6% 100%,4.4% 100%,2.4% 88%);
    display:flex;align-items:center;justify-content:center;}
  .mc-banner-outer{width:112mm;height:14mm;background:${GOLD};}
  .mc-banner-inner{width:calc(100% - 4px);height:calc(100% - 4px);color:#fff;
    background:linear-gradient(to bottom,#A80F1F,#7E0A16);}
  .mc-banner-text{font-family:${BLACKLETTER};font-size:31px;line-height:1;font-weight:700;
    white-space:nowrap;text-shadow:0 1px 0 rgba(0,0,0,.35);}

  /* ---------- WATERMARK ---------- */
  .mc-watermark{position:absolute;left:50%;top:56%;transform:translate(-50%,-50%);width:105mm;
    opacity:.07;z-index:1;pointer-events:none;}
  .mc-watermark img{width:100%;display:block;}

  /* ---------- REG NO (vertical, right) ---------- */
  .mc-regno-side{position:absolute;right:15mm;top:52mm;z-index:10;
    writing-mode:vertical-rl;transform:rotate(180deg);display:flex;gap:6px;
    white-space:nowrap;font-size:12px;}

  /* ---------- CONTENT ---------- */
  .mc-content{position:relative;z-index:5;margin:5mm 16mm 0;}

  .mc-top-block{display:flex;align-items:center;}
  .mc-slno-side{width:18mm;flex-shrink:0;display:flex;align-items:center;
    justify-content:flex-start;padding-left:2mm;}
  .mc-slno-vert{writing-mode:vertical-rl;transform:rotate(180deg);display:flex;gap:6px;
    white-space:nowrap;font-size:12px;}
  .mc-top-block table{flex:1;margin-right:18mm;width:auto;}

  .mc-table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:12.5px;}
  .mc-table td{border:1px solid ${TABLE_BORDER};padding:4px 8px;vertical-align:middle;height:8.4mm;
    font-weight:400;background:rgba(255,253,248,.35);word-wrap:break-word;}
  .mc-table td.val{padding-left:9px;}

  .mc-gap{height:4mm;}

  .mc-table tr.section-header td{text-align:center;font-weight:700;letter-spacing:.4px;
    font-size:12.5px;height:8.6mm;}
  .mc-table td.age-cell{text-align:center;padding:4px 2px;}
  .mc-table tr.age-row td{height:9.2mm;}

  .mc-dob{display:flex;align-items:center;padding-left:12px;}
  .mc-dob .box{display:inline-block;text-align:center;}
  .mc-dob .d,.mc-dob .m{width:22px;} .mc-dob .y{width:38px;}
  .mc-dob .sep{display:inline-block;width:24px;text-align:center;}

  .mc-table tr.addr-row td{height:24mm;}
  .mc-table td.addr-val{white-space:pre-line;line-height:1.45;}

  /* ---------- CERTIFY + FOOTER ---------- */
  .mc-certify{position:relative;z-index:5;text-align:center;margin:5mm 14mm 0;
    font-size:13.5px;line-height:1.5;}

  .mc-footer{position:absolute;z-index:5;left:16mm;right:16mm;bottom:34mm;
    display:grid;grid-template-columns:1fr 1fr 1fr;align-items:end;}
  .mc-footer-left{font-size:13px;line-height:1.25;}
  .mc-footer-left .row{display:flex;align-items:baseline;margin-bottom:5px;}
  .mc-footer-left .k{width:14mm;}
  .mc-footer-left .v{font-size:13px;}
  .mc-footer-center{text-align:center;font-size:12.5px;padding-bottom:2px;}
  .mc-footer-right{display:flex;justify-content:flex-end;}
  .mc-sign{width:57mm;text-align:center;border-top:1px solid #444;padding-top:6px;font-size:12.5px;}

  @media print{
    html,body{margin:0;padding:0;background:white;}
    .mc-page{margin:0 !important;box-shadow:none !important;}
  }
`;

// ============================================================
// HELPERS
// ============================================================

const isNotEmpty = (v) => {
  if (v === null || v === undefined) return false;
  if (typeof v === "string") {
    const s = v.trim();
    if (!s || s.toLowerCase() === "null" || s.toLowerCase() === "undefined")
      return false;
  }
  return true;
};

const safe = (v, fallback = "N/A") => (isNotEmpty(v) ? v : fallback);

const formatLongDate = (dateString) => {
  if (!dateString) return "N/A";
  try {
    const d = new Date(dateString);
    if (Number.isNaN(d.getTime())) return dateString;
    return d.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "long",
      year: "numeric",
    });
  } catch {
    return dateString;
  }
};

const dobTriplet = (dateString) => {
  const blank = { dd: "--", mm: "--", yyyy: "----" };
  if (!dateString) return blank;
  try {
    const d = new Date(dateString);
    if (Number.isNaN(d.getTime())) return blank;
    return {
      dd: String(d.getDate()).padStart(2, "0"),
      mm: String(d.getMonth() + 1).padStart(2, "0"),
      yyyy: String(d.getFullYear()),
    };
  } catch {
    return blank;
  }
};

const ageBetween = (dob, refDate) => {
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

// ============================================================
// CERTIFICATE BODY
// ============================================================

const CertificateBody = ({ r, printRef, churchData }) => {
  // ---------------- DATA ----------------

  const groomName = safe(
    pick(r, ["groom_name", "groom_member_name", "groom"], null)
  );
  const brideName = safe(
    pick(r, ["bride_name", "bride_member_name", "bride"], null)
  );

  const groomFather = safe(pick(r, ["groom_father", "groom_father_name"], null));
  const groomMother = safe(pick(r, ["groom_mother", "groom_mother_name"], null));
  const brideFather = safe(pick(r, ["bride_father", "bride_father_name"], null));
  const brideMother = safe(pick(r, ["bride_mother", "bride_mother_name"], null));

  const groomDob = pick(r, ["groom_dob", "groom_date_of_birth"], null);
  const brideDob = pick(r, ["bride_dob", "bride_date_of_birth"], null);

  const groomHouse = safe(
    pick(r, ["groom_house_name", "groom_family_name"], null)
  );
  const brideHouse = safe(
    pick(r, ["bride_house_name", "bride_family_name"], null)
  );

  const groomAddress = safe(pick(r, ["groom_address"], null));
  const brideAddress = safe(pick(r, ["bride_address"], null));

  const groomEmail = safe(pick(r, ["groom_email"], null));
  const brideEmail = safe(pick(r, ["bride_email"], null));

  const groomPhone = safe(pick(r, ["groom_phone", "groom_mobile"], null));
  const bridePhone = safe(pick(r, ["bride_phone", "bride_mobile"], null));

  const marriageDate = pick(
    r,
    ["date", "marriage_date", "date_of_marriage", "married_on"],
    null
  );

  const registerNumber = safe(pick(r, ["register_number", "reg_no"], null));
  const slNo = safe(pick(r, ["id", "sl_no", "serial_number"], null));

  const chiefCelebrant = safe(
    pick(
      r,
      ["minister_of_marriage", "priest_name", "vicar_name", "chief_celebrant"],
      null
    )
  );

  const placeOfMarriage = safe(
    pick(r, ["place_of_marriage", "place", "church_name"], null)
  );

  const churchName = safe(
    pick(r, ["church_name", "parish_name", "parish"], null) || churchData.name
  );

  const churchCity = safe(
    pick(r, ["church_city", "city", "place"], null) || churchData.city
  );

  const dioceseName = safe(
    pick(r, ["diocese_name", "diocese"], null) || churchData.diocese
  );

  // Certificate issue date = today
  const issueDate = formatLongDate(new Date().toISOString());

  // Absolute URL so the crest loads in the print window / PDF capture too
  const logoUrl =
    typeof window !== "undefined"
      ? new URL(LOGO_PATH, window.location.origin).href
      : LOGO_PATH;

  const groomDobT = dobTriplet(groomDob);
  const brideDobT = dobTriplet(brideDob);
  const groomAge = ageBetween(groomDob, marriageDate);
  const brideAge = ageBetween(brideDob, marriageDate);

  const dobCells = (age, t) => (
    <>
      <td className="age-cell">{age}</td>
      <td>
        <div className="mc-dob">
          <span className="box d">{t.dd}</span>
          <span className="sep">:</span>
          <span className="box m">{t.mm}</span>
          <span className="sep">:</span>
          <span className="box y">{t.yyyy}</span>
        </div>
      </td>
    </>
  );

  // ---------------- RENDER ----------------

  return (
    <Box
      ref={printRef}
      id="marriage-report-certificate"
      bg="#FFFFFF"
      boxShadow="0 3px 15px rgba(0,0,0,0.15)"
      mx="auto"
      my={4}
      w="210mm"
      maxW="100%"
      overflowX="auto"
    >
      <div className="mc-page">
        {/* ORNAMENTAL FRAME */}
        <div className="mc-orn mc-orn-top" />
        <div className="mc-orn mc-orn-bottom" />
        <div className="mc-orn mc-orn-left" />
        <div className="mc-orn mc-orn-right" />
        <div className="mc-frame-thin" />
        <div className="mc-frame-thick" />

        {/* WATERMARK */}
        <div className="mc-watermark">
          <img
            src={logoUrl}
            alt=""
            crossOrigin="anonymous"
            onError={(e) => {
              e.currentTarget.style.display = "none";
            }}
          />
        </div>

        {/* HEADER */}
        <div className="mc-header">
          <div className="mc-logo-wrap">
            <img
              className="mc-logo-img"
              src={logoUrl}
              alt="Church crest"
              crossOrigin="anonymous"
              onError={(e) => {
                e.currentTarget.style.visibility = "hidden";
              }}
            />
          </div>
          <div className="mc-church">
            <div className="mc-church-name">Malankara Orthodox</div>
            <div className="mc-church-name">Syrian Church</div>
          </div>
          <div />
        </div>

        {/* TITLE */}
        <div className="mc-title-area">
          <div className="mc-banner-outer">
            <div className="mc-banner-inner">
              <span className="mc-banner-text">Marriage Certificate</span>
            </div>
          </div>
        </div>

        {/* REG NO (vertical, right) */}
        <div className="mc-regno-side">
          <span>Reg. No.</span>
          <span>{registerNumber}</span>
        </div>

        {/* CONTENT */}
        <div className="mc-content">
          {/* Sl. No. + Diocese / Parish */}
          <div className="mc-top-block">
            <div className="mc-slno-side">
              <div className="mc-slno-vert">
                <span>Sl. No.</span>
                <span>{slNo}</span>
              </div>
            </div>

            <table className="mc-table">
              <colgroup>
                <col style={{ width: "17.6%" }} />
                <col style={{ width: "82.4%" }} />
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
          </div>

          <div className="mc-gap" />

          {/* MAIN DETAILS */}
          <table className="mc-table">
            <colgroup>
              <col style={{ width: "20.6%" }} />
              <col style={{ width: "6.8%" }} />
              <col style={{ width: "31.7%" }} />
              <col style={{ width: "6.6%" }} />
              <col style={{ width: "34.3%" }} />
            </colgroup>
            <tbody>
              <tr className="section-header">
                <td />
                <td colSpan={2}>BRIDEGROOM</td>
                <td colSpan={2}>BRIDE</td>
              </tr>

              <tr>
                <td>Name</td>
                <td className="val" colSpan={2}>{groomName}</td>
                <td className="val" colSpan={2}>{brideName}</td>
              </tr>

              <tr className="age-row">
                <td>Age, Date of Birth</td>
                {dobCells(groomAge, groomDobT)}
                {dobCells(brideAge, brideDobT)}
              </tr>

              <tr>
                <td>Parish</td>
                <td className="val" colSpan={2}>{groomHouse}</td>
                <td className="val" colSpan={2}>{brideHouse}</td>
              </tr>

              <tr>
                <td>Name of Father</td>
                <td className="val" colSpan={2}>{groomFather}</td>
                <td className="val" colSpan={2}>{brideFather}</td>
              </tr>

              <tr>
                <td>Name of Mother</td>
                <td className="val" colSpan={2}>{groomMother}</td>
                <td className="val" colSpan={2}>{brideMother}</td>
              </tr>

              <tr className="addr-row">
                <td>Address</td>
                <td className="val addr-val" colSpan={2}>{groomAddress}</td>
                <td className="val addr-val" colSpan={2}>{brideAddress}</td>
              </tr>

              <tr>
                <td>E-mail</td>
                <td className="val" colSpan={2}>{groomEmail}</td>
                <td className="val" colSpan={2}>{brideEmail}</td>
              </tr>

              <tr>
                <td>Phone</td>
                <td className="val" colSpan={2}>{groomPhone}</td>
                <td className="val" colSpan={2}>{bridePhone}</td>
              </tr>

              <tr>
                <td>Date of Marriage</td>
                <td className="val" colSpan={4}>{formatLongDate(marriageDate)}</td>
              </tr>

              <tr>
                <td>Place of Marriage</td>
                <td className="val" colSpan={4}>{placeOfMarriage}</td>
              </tr>

              <tr>
                <td>Chief Celebrant</td>
                <td className="val" colSpan={4}>{chiefCelebrant}</td>
              </tr>
            </tbody>
          </table>
        </div>

        {/* CERTIFICATION */}
        <div className="mc-certify">
          I do hereby certify that the above is a true and faithful extract of
          <br />
          English Translation from the Register of Marriages maintained at this Parish.
        </div>

        {/* FOOTER */}
        <div className="mc-footer">
          <div className="mc-footer-left">
            <div className="row">
              <span className="k">Place :</span>
              <span className="v">{churchCity}</span>
            </div>
            <div className="row">
              <span className="k">Date :</span>
              <span className="v">{issueDate}</span>
            </div>
          </div>

          <div className="mc-footer-center">SEAL</div>

          <div className="mc-footer-right">
            <div className="mc-sign">Name and Signature of Vicar</div>
          </div>
        </div>
      </div>
    </Box>
  );
};

// ============================================================
// PAGE
// ============================================================

const STYLE_ID = "marriage-report-cert-styles";

const MarriageCertificatePage = () => {
  const [printRef, setPrintRef] = useState(null);

  const [churchData, setChurchData] = useState({
    name: "",
    city: "",
    diocese: "",
  });

  useEffect(() => {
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
  }, []);

  // Inject the A4 certificate CSS (always refresh so edits apply on reload)
  useEffect(() => {
    let tag = document.getElementById(STYLE_ID);
    if (!tag) {
      tag = document.createElement("style");
      tag.id = STYLE_ID;
      document.head.appendChild(tag);
    }
    tag.innerHTML = CERTIFICATE_STYLES;
  }, []);

  const handlePrint = () => {
    if (!printRef) return;

    const win = window.open("", "_blank", "width=1200,height=1000");
    if (!win) {
      alert("Please allow pop-ups to print the certificate.");
      return;
    }

    const content = printRef.innerHTML;

    win.document.write(`
      <!DOCTYPE html>
      <html>
        <head>
          <title>Marriage Certificate</title>
          <meta charset="UTF-8">
          <style>
            ${FONT_IMPORT}
            * { box-sizing: border-box; margin: 0; padding: 0; }
            html, body {
              margin: 0; padding: 0;
              background: white;
              font-family: Georgia, "Times New Roman", serif;
              -webkit-print-color-adjust: exact;
              print-color-adjust: exact;
            }
            @page { size: A4 portrait; margin: 0; }
            ${CERTIFICATE_STYLES.replace(FONT_IMPORT, "")}
          </style>
        </head>
        <body>${content}</body>
      </html>
    `);

    win.document.close();
    win.focus();

    setTimeout(() => {
      win.print();
      setTimeout(() => win.close(), 300);
    }, 1000);
  };

  const handleDownloadPDF = async () => {
    if (!printRef) return;

    try {
      const html2pdf = (await import("html2pdf.js")).default;
      if (document.fonts?.ready) await document.fonts.ready;

      await html2pdf()
        .set({
          margin: 0,
          filename: `Marriage-Certificate-Report.pdf`,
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
            orientation: "p",
            unit: "mm",
            format: "a4",
            compress: true,
          },
          pagebreak: { mode: ["avoid-all", "css", "legacy"] },
        })
        .from(printRef)
        .save();
    } catch (error) {
      console.error("PDF generation error:", error);
      alert("Failed to generate PDF. Please try again.");
    }
  };

  return (
    <CertificateShell type="marriage">
      {(r) => (
        <Box>
          {/* ACTION BAR */}
          <Flex justify="flex-end" align="center" gap={2} mb={3}>
            <HStack gap={3}>
              <Button
                h="36px"
                px={5}
                variant="outline"
                borderColor="#E32626"
                color="#E32626"
                bg="#FFFFFF"
                fontSize="12px"
                fontWeight="600"
                borderRadius="6px"
                onClick={handleDownloadPDF}
                _hover={{ bg: "#FFF5F5" }}
              >
                <LuFileDown size={15} />
                <Text ml="6px">Download PDF</Text>
              </Button>

              <Button
                h="36px"
                px={6}
                bg="#B40000"
                color="#FFFFFF"
                fontSize="12px"
                fontWeight="600"
                borderRadius="6px"
                onClick={handlePrint}
                _hover={{ bg: "#8F0000" }}
              >
                <LuPrinter size={15} />
                <Text ml="6px">Print</Text>
              </Button>
            </HStack>
          </Flex>

          {/* CERTIFICATE */}
          <CertificateBody r={r} printRef={setPrintRef} churchData={churchData} />
        </Box>
      )}
    </CertificateShell>
  );
};

export default MarriageCertificatePage;