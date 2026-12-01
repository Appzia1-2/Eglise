// src/pages/reports/BaptismCertificatePage.jsx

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
// STYLES (scoped with .bc- prefix so nothing leaks)
// ============================================================

const CERTIFICATE_STYLES = `
  ${FONT_IMPORT}

  .bc-page{
    width:210mm;height:297mm;min-height:297mm;position:relative;overflow:hidden;
    margin:0 auto;box-sizing:border-box;color:#1a1a1a;
    background:radial-gradient(circle at 50% 45%,rgba(255,255,255,.7),transparent 60%),${PAPER};
    font-family:Georgia,"Times New Roman",serif;
  }
  .bc-page *{box-sizing:border-box;}

  /* ---------- FRAME ---------- */
  .bc-orn{position:absolute;z-index:20;pointer-events:none;}
  .bc-orn-top,.bc-orn-bottom{left:4.5mm;right:4.5mm;height:12px;background-image:${ORN_H};
    background-repeat:repeat-x;background-position:center;}
  .bc-orn-top{top:4.5mm;} .bc-orn-bottom{bottom:4.5mm;}
  .bc-orn-left,.bc-orn-right{top:4.5mm;bottom:4.5mm;width:12px;background-image:${ORN_V};
    background-repeat:repeat-y;background-position:center;}
  .bc-orn-left{left:4.5mm;} .bc-orn-right{right:4.5mm;}
  .bc-frame-thin{position:absolute;inset:8.8mm;border:1px solid #D9786A;z-index:19;pointer-events:none;}
  .bc-frame-thick{position:absolute;inset:10.2mm;border:2.2px solid #B40000;z-index:19;pointer-events:none;}

  /* ---------- HEADER ---------- */
  .bc-header{position:relative;z-index:10;margin:0 16mm;padding-top:15mm;
    display:grid;grid-template-columns:40mm 1fr 13mm;align-items:center;}
  .bc-logo-wrap{padding-left:9mm;}
  .bc-logo-img{width:30mm;height:auto;display:block;}
  .bc-church{text-align:center;}
  .bc-church-name{color:${MAROON};font-family:${BLACKLETTER};font-size:38px;line-height:1.02;
    font-weight:700;white-space:nowrap;}

  /* ---------- BANNER ---------- */
  .bc-title-area{position:relative;z-index:10;margin-top:2.5mm;display:flex;justify-content:center;}
  .bc-banner-outer,.bc-banner-inner{
    clip-path:polygon(0 50%,2.2% 12%,4% 0,96% 0,97.8% 12%,100% 50%,97.8% 88%,96% 100%,4% 100%,2.2% 88%);
    display:flex;align-items:center;justify-content:center;}
  .bc-banner-outer{width:128mm;height:14.5mm;background:${GOLD};}
  .bc-banner-inner{width:calc(100% - 4px);height:calc(100% - 4px);color:#fff;
    background:linear-gradient(to bottom,#A80F1F,#7E0A16);}
  .bc-banner-text{font-family:${BLACKLETTER};font-size:33px;line-height:1;font-weight:700;
    white-space:nowrap;text-shadow:0 1px 0 rgba(0,0,0,.35);}

  /* ---------- WATERMARK ---------- */
  .bc-watermark{position:absolute;left:50%;top:56%;transform:translate(-50%,-50%);width:105mm;
    opacity:.07;z-index:1;pointer-events:none;}
  .bc-watermark img{width:100%;display:block;}

  /* ---------- CONTENT ---------- */
  .bc-content{position:relative;z-index:5;margin:5mm 16mm 0;}

  .bc-top-block{display:flex;align-items:stretch;}
  .bc-slno-side{width:13mm;flex-shrink:0;display:flex;align-items:center;justify-content:center;}
  .bc-slno-vert{writing-mode:vertical-rl;transform:rotate(180deg);display:flex;gap:6px;
    white-space:nowrap;font-size:11.5px;}

  .bc-table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:13px;}
  .bc-table td{border:1px solid ${TABLE_BORDER};padding:4px 8px;vertical-align:middle;height:8.4mm;
    font-weight:400;background:rgba(255,253,248,.35);}
  .bc-table td.val{padding-left:14px;}
  .bc-table .regno{text-align:right;padding-right:22px;}

  .bc-gap{height:3.2mm;}

  .bc-dob{display:flex;align-items:center;}
  .bc-dob .box{display:inline-block;text-align:center;}
  .bc-dob .d,.bc-dob .m{width:22px;} .bc-dob .y{width:40px;}
  .bc-dob .sep{display:inline-block;width:28px;text-align:center;}
  .bc-table td.sex-cell{padding-left:10px;}
  .bc-table td.sex-cell .sex-val{margin-left:22px;}

  .bc-table tr.addr-header td{height:7.8mm;text-align:center;}
  .bc-table tr.addr-body td{height:19mm;vertical-align:top;padding:8px 14px 6px 36px;
    line-height:1.45;font-size:12.5px;white-space:pre-line;}
  .bc-table tr.addr-body td.same{text-align:center;padding:8px 10px 6px;font-size:11.5px;}

  .bc-contact td{height:7.6mm;font-size:13px;}
  .bc-contact td.small{font-size:12px;}

  /* ---------- CERTIFY + FOOTER ---------- */
  .bc-certify{position:relative;z-index:5;text-align:center;margin:5mm 16mm 0;font-size:13px;line-height:1.4;}

  .bc-footer{position:absolute;z-index:5;left:16mm;right:16mm;bottom:36mm;
    display:grid;grid-template-columns:1fr 1fr 1fr;align-items:end;}
  .bc-footer-left{font-size:13px;line-height:1.25;}
  .bc-footer-left .row{display:flex;align-items:baseline;margin-bottom:4px;}
  .bc-footer-left .k{width:17mm;}
  .bc-footer-left .v{font-size:11px;}
  .bc-footer-center{text-align:center;font-size:12px;padding-bottom:4px;}
  .bc-footer-right{display:flex;justify-content:flex-end;}
  .bc-sign{width:48mm;text-align:center;border-top:1px solid #444;padding-top:4px;
    font-size:11.5px;margin-right:3mm;}

  @media print{
    html,body{margin:0;padding:0;background:white;}
    .bc-page{margin:0 !important;box-shadow:none !important;}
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

// ============================================================
// CERTIFICATE BODY
// ============================================================

const CertificateBody = ({ r, printRef, churchData }) => {
  // ---------------- DATA ----------------

  const childName = safe(pick(r, ["name", "member_name", "child_name"], null));
  const baptismalName = safe(pick(r, ["baptismal_name", "baptism_name"], null));
  const gender = safe(pick(r, ["gender", "sex"], null));

  const dateOfBirth = pick(r, ["dob", "date_of_birth"], null);
  const dateOfBaptism = pick(
    r,
    ["date_of_baptism", "baptism_date", "baptised_on"],
    null
  );

  const placeOfBaptism = safe(
    pick(r, ["parish_of_baptism", "place_of_baptism", "church_name"], null)
  );

  const fatherName = safe(pick(r, ["father_name"], null));
  const motherName = safe(pick(r, ["mother_name"], null));

  const permanentAddress = safe(pick(r, ["permanent_address", "address"], null));

  const presentRaw = pick(r, ["present_address", "address"], null);
  const presentIsSame =
    !isNotEmpty(presentRaw) || presentRaw === permanentAddress;
  const presentAddress = presentIsSame
    ? "Same as Permanent Address"
    : presentRaw;

  const email = safe(pick(r, ["email", "member_email"], null));
  const phone = safe(
    pick(r, ["mobile_number", "phone_number", "mobile_no", "phone_no"], null)
  );

  const godParent = safe(
    pick(r, ["god_father", "god_mother", "god_parent"], null)
  );

  const chiefCelebrant = safe(
    pick(r, ["priest_name", "vicar_name", "baptised_by"], null)
  );

  const registerNumber = safe(pick(r, ["register_number", "reg_no"], null));
  const slNo = safe(pick(r, ["id", "sl_no", "serial_number"], null));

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

  const dobT = dobTriplet(dateOfBirth);

  // ---------------- RENDER ----------------

  return (
    <Box
      ref={printRef}
      id="baptism-report-certificate"
      bg="#FFFFFF"
      boxShadow="0 3px 15px rgba(0,0,0,0.15)"
      mx="auto"
      my={4}
      w="210mm"
      maxW="100%"
      overflowX="auto"
    >
      <div className="bc-page">
        {/* ORNAMENTAL FRAME */}
        <div className="bc-orn bc-orn-top" />
        <div className="bc-orn bc-orn-bottom" />
        <div className="bc-orn bc-orn-left" />
        <div className="bc-orn bc-orn-right" />
        <div className="bc-frame-thin" />
        <div className="bc-frame-thick" />

        {/* WATERMARK */}
        <div className="bc-watermark">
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
        <div className="bc-header">
          <div className="bc-logo-wrap">
            <img
              className="bc-logo-img"
              src={logoUrl}
              alt="Church crest"
              crossOrigin="anonymous"
              onError={(e) => {
                e.currentTarget.style.visibility = "hidden";
              }}
            />
          </div>
          <div className="bc-church">
            <div className="bc-church-name">Malankara Orthodox</div>
            <div className="bc-church-name">Syrian Church</div>
          </div>
          <div />
        </div>

        {/* TITLE */}
        <div className="bc-title-area">
          <div className="bc-banner-outer">
            <div className="bc-banner-inner">
              <span className="bc-banner-text">Baptism Certificate</span>
            </div>
          </div>
        </div>

        {/* CONTENT */}
        <div className="bc-content">
          {/* Sl. No. + Diocese / Parish */}
          <div className="bc-top-block">
            <div className="bc-slno-side">
              <div className="bc-slno-vert">
                <span>Sl. No.</span>
                <span>{slNo}</span>
              </div>
            </div>

            <table className="bc-table">
              <colgroup>
                <col style={{ width: "21%" }} />
                <col style={{ width: "49%" }} />
                <col style={{ width: "30%" }} />
              </colgroup>
              <tbody>
                <tr>
                  <td>Diocese</td>
                  <td className="val">{dioceseName}</td>
                  <td className="regno">Reg. No.: {registerNumber}</td>
                </tr>
                <tr>
                  <td>Parish</td>
                  <td className="val" colSpan={2}>{churchName}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="bc-gap" />

          {/* MAIN DETAILS */}
          <table className="bc-table">
            <colgroup>
              <col style={{ width: "31.5%" }} />
              <col style={{ width: "18.9%" }} />
              <col style={{ width: "21.6%" }} />
              <col style={{ width: "28%" }} />
            </colgroup>
            <tbody>
              <tr>
                <td>Official Name of the Child</td>
                <td className="val" colSpan={3}>{childName}</td>
              </tr>
              <tr>
                <td>Baptismal Name of the Child</td>
                <td className="val" colSpan={3}>{baptismalName}</td>
              </tr>
              <tr>
                <td>Date of Birth</td>
                <td className="val" colSpan={2}>
                  <div className="bc-dob">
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
              <tr>
                <td>Date of Baptism</td>
                <td className="val" colSpan={3}>{formatLongDate(dateOfBaptism)}</td>
              </tr>
              <tr>
                <td>Place of Baptism</td>
                <td className="val" colSpan={3}>{placeOfBaptism}</td>
              </tr>
              <tr>
                <td>Name of Father</td>
                <td className="val" colSpan={3}>{fatherName}</td>
              </tr>
              <tr>
                <td>Name of Mother</td>
                <td className="val" colSpan={3}>{motherName}</td>
              </tr>

              <tr className="addr-header">
                <td colSpan={2}>Permanent Address</td>
                <td colSpan={2}>Present Address</td>
              </tr>
              <tr className="addr-body">
                <td colSpan={2}>{permanentAddress}</td>
                <td colSpan={2} className={presentIsSame ? "same" : ""}>
                  {presentAddress}
                </td>
              </tr>
            </tbody>
          </table>

          {/* CONTACT / PEOPLE */}
          <table className="bc-table bc-contact">
            <colgroup>
              <col style={{ width: "27.2%" }} />
              <col style={{ width: "72.8%" }} />
            </colgroup>
            <tbody>
              <tr>
                <td>Email</td>
                <td className="val">{email}</td>
              </tr>
              <tr>
                <td>Phone</td>
                <td className="val">{phone}</td>
              </tr>
              <tr>
                <td className="small">Name of God Father/ Mother</td>
                <td className="val">{godParent}</td>
              </tr>
              <tr>
                <td>Chief Celebrant</td>
                <td className="val">{chiefCelebrant}</td>
              </tr>
            </tbody>
          </table>
        </div>

        {/* CERTIFICATION */}
        <div className="bc-certify">
          I do hereby certify that the above is a true copy of an entry in the
          <br />
          Baptism Register maintained at this Parish.
        </div>

        {/* FOOTER */}
        <div className="bc-footer">
          <div className="bc-footer-left">
            <div className="row">
              <span className="k">Place :</span>
              <span className="v">{churchCity}</span>
            </div>
            <div className="row">
              <span className="k">Date :</span>
              <span className="v">{issueDate}</span>
            </div>
          </div>

          <div className="bc-footer-center">SEAL</div>

          <div className="bc-footer-right">
            <div className="bc-sign">Name and Signature of Vicar</div>
          </div>
        </div>
      </div>
    </Box>
  );
};

// ============================================================
// PAGE
// ============================================================

const STYLE_ID = "baptism-report-cert-styles";

const BaptismCertificatePage = () => {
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
          <title>Baptism Certificate</title>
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
          filename: `Baptism-Certificate-Report.pdf`,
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
    <CertificateShell type="baptism">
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

export default BaptismCertificatePage;