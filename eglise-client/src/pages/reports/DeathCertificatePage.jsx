// src/pages/reports/DeathCertificatePage.jsx

import React, { useEffect, useState } from "react";

import CertificateShell from "./CertificateShell";
import { pick, formatDate } from "./reportConfig";
import { getMyChurch } from "../../api/registryServices";

// ============================================================
// CONFIG
// ============================================================

// Crest image in /public (same file for all certificates).
const LOGO_PATH = "/malankara-logo.png";

const FONT_IMPORT =
  "@import url('https://fonts.googleapis.com/css2?family=UnifrakturCook:wght@700&family=UnifrakturMaguntia&display=swap');";

// ============================================================
// COLORS
// ============================================================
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
// STYLES (scoped with .dc- prefix so nothing leaks)
// ============================================================
const STYLES = `
  ${FONT_IMPORT}

  .dc-page{
    width:210mm;height:297mm;min-height:297mm;position:relative;overflow:hidden;
    margin:0 auto;box-sizing:border-box;color:#1a1a1a;
    background:radial-gradient(circle at 50% 45%,rgba(255,255,255,.7),transparent 60%),${PAPER};
    font-family:Georgia,"Times New Roman",serif;
  }
  .dc-page *{box-sizing:border-box;}

  /* ---------- FRAME ---------- */
  .dc-orn{position:absolute;z-index:20;pointer-events:none;}
  .dc-orn-top,.dc-orn-bottom{left:4.5mm;right:4.5mm;height:12px;background-image:${ORN_H};
    background-repeat:repeat-x;background-position:center;}
  .dc-orn-top{top:4.5mm;} .dc-orn-bottom{bottom:4.5mm;}
  .dc-orn-left,.dc-orn-right{top:4.5mm;bottom:4.5mm;width:12px;background-image:${ORN_V};
    background-repeat:repeat-y;background-position:center;}
  .dc-orn-left{left:4.5mm;} .dc-orn-right{right:4.5mm;}
  .dc-frame-thin{position:absolute;inset:8.8mm;border:1px solid #D9786A;z-index:19;pointer-events:none;}
  .dc-frame-thick{position:absolute;inset:10.2mm;border:2.2px solid #B40000;z-index:19;pointer-events:none;}

  /* ---------- HEADER ---------- */
  .dc-header{position:relative;z-index:10;margin:0 16mm;padding-top:15mm;
    display:grid;grid-template-columns:40mm 1fr 13mm;align-items:center;}
  .dc-logo-wrap{padding-left:9mm;}
  .dc-logo-img{width:30mm;height:auto;display:block;}
  .dc-church{text-align:center;}
  .dc-church-name{color:${MAROON};font-family:${BLACKLETTER};font-size:38px;line-height:1.02;
    font-weight:700;white-space:nowrap;}

  /* ---------- BANNER ---------- */
  .dc-title-area{position:relative;z-index:10;margin-top:3.5mm;display:flex;justify-content:center;}
  .dc-banner-outer,.dc-banner-inner{
    clip-path:polygon(0 50%,2.2% 12%,4% 0,96% 0,97.8% 12%,100% 50%,97.8% 88%,96% 100%,4% 100%,2.2% 88%);
    display:flex;align-items:center;justify-content:center;}
  .dc-banner-outer{width:128mm;height:14.5mm;background:${GOLD};}
  .dc-banner-inner{width:calc(100% - 4px);height:calc(100% - 4px);color:#fff;
    background:linear-gradient(to bottom,#A80F1F,#7E0A16);}
  .dc-banner-text{font-family:${BLACKLETTER};font-size:29px;line-height:1;font-weight:700;
    white-space:nowrap;text-shadow:0 1px 0 rgba(0,0,0,.35);}

  /* ---------- WATERMARK ---------- */
  .dc-watermark{position:absolute;left:50%;top:56%;transform:translate(-50%,-50%);width:105mm;
    opacity:.07;z-index:1;pointer-events:none;}
  .dc-watermark img{width:100%;display:block;}

  /* ---------- CONTENT ---------- */
  .dc-content{position:relative;z-index:5;margin:5mm 16mm 0;}

  .dc-top-block{display:flex;align-items:center;}
  .dc-slno-side{width:19mm;flex-shrink:0;display:flex;align-items:center;justify-content:flex-start;padding-left:2mm;}
  .dc-regno-side{width:16mm;flex-shrink:0;display:flex;align-items:center;justify-content:center;
    position:relative;top:-3mm;}
  .dc-vert{writing-mode:vertical-rl;transform:rotate(180deg);display:flex;gap:6px;
    white-space:nowrap;font-size:12px;}
  .dc-top-block table{flex:1;width:auto;}

  .dc-table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:14px;}
  .dc-table td{border:1px solid ${TABLE_BORDER};padding:4px 8px;vertical-align:middle;height:11mm;
    font-weight:400;background:rgba(255,253,248,.35);word-wrap:break-word;}
  .dc-table td.val{padding-left:15px;}

  .dc-gap{height:4mm;}
  .dc-table tr.name-row td{height:12.5mm;}
  .dc-table tr.age-row td{height:13mm;}
  .dc-table td.age-cell{text-align:center;padding:4px 2px;}
  .dc-table tr.addr-row td{height:32mm;}
  .dc-table td.addr-val{white-space:pre-line;line-height:1.5;}

  .dc-dob{display:flex;align-items:center;padding-left:26px;}
  .dc-dob .box{display:inline-block;text-align:center;}
  .dc-dob .d,.dc-dob .m{width:26px;} .dc-dob .y{width:44px;}
  .dc-dob .sep{display:inline-block;width:38px;text-align:center;}
  .dc-table td.sex-cell{padding-left:16px;}
  .dc-table td.sex-cell .sex-val{margin-left:22px;}

  .dc-second td.val{padding-left:24px;}
  .dc-second tr.house-row td{height:16mm;}
  .dc-second td.house-lbl{font-size:13px;line-height:1.3;}

  /* ---------- CERTIFY + FOOTER ---------- */
  .dc-certify{position:relative;z-index:5;text-align:center;margin:5mm 14mm 0;font-size:14px;line-height:1.5;}

  .dc-footer{position:absolute;z-index:5;left:17mm;right:16.5mm;bottom:34mm;
    display:grid;grid-template-columns:1fr 1fr 1fr;align-items:end;}
  .dc-footer-left{font-size:13.5px;line-height:1.25;}
  .dc-footer-left .row{display:flex;align-items:baseline;margin-bottom:6px;}
  .dc-footer-left .k{width:17.5mm;}
  .dc-footer-left .v{font-size:12px;}
  .dc-footer-center{text-align:center;font-size:12.5px;padding-bottom:2px;}
  .dc-footer-right{display:flex;justify-content:flex-end;}
  .dc-sign{width:58mm;text-align:center;border-top:1px solid #444;padding-top:6px;font-size:12px;}

  @media print{
    .dc-page{margin:0 !important;width:210mm;height:297mm;box-shadow:none !important;}
  }
`;

// ============================================================
// HELPERS
// ============================================================
const clean = (v) =>
  v === undefined || v === null || v === "" || v === "-" ? "N/A" : v;

const cap = (v) =>
  typeof v === "string" && v !== "-" && v !== "N/A"
    ? v.charAt(0).toUpperCase() + v.slice(1).toLowerCase()
    : v;

const getDobTriplet = (value) => {
  const blank = { dd: "--", mm: "--", yyyy: "----" };
  if (!value || value === "-") return blank;
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return blank;
  return {
    dd: String(d.getDate()).padStart(2, "0"),
    mm: String(d.getMonth() + 1).padStart(2, "0"),
    yyyy: String(d.getFullYear()),
  };
};

// ============================================================
// PAGE
// ============================================================
const DeathCertificatePage = () => {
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

  // Absolute URL so the crest also loads in the print window / PDF capture
  const logoUrl =
    typeof window !== "undefined"
      ? new URL(LOGO_PATH, window.location.origin).href
      : LOGO_PATH;

  return (
    <CertificateShell type="death">
      {(r) => {
        const name = clean(pick(r, ["name", "member_name", "deceased_name"]));

        const diocese = clean(pick(r, ["diocese_name"]) || churchData.diocese);
        const church = clean(pick(r, ["church_name"]) || churchData.name);
        const churchCity = pick(r, ["place", "church_city"]) || churchData.city;

        const slNo = clean(pick(r, ["sl_no", "id"]));
        const regNo = clean(
          pick(r, ["register_number", "reg_no", "registration_number"])
        );

        const age = clean(pick(r, ["age_at_death", "age"]));
        const dob = pick(r, ["date_of_birth", "dob"], null);
        const dobT = getDobTriplet(dob);
        const gender = clean(cap(pick(r, ["gender"])));
        const address = clean(pick(r, ["address", "member_address"]));
        const houseNo = clean(
          pick(r, ["house_no", "house_number", "house_name", "member_id"])
        );

        const diedRaw = pick(r, ["died_on", "date_of_death", "death_date"], null);
        const funeralRaw = pick(
          r,
          ["funeral_on", "burial_date", "buried_on"],
          null
        );
        const celebrant = clean(
          pick(r, ["priest_name", "vicar_name", "minister_name"])
        );

        return (
          <Box_ScrollWrap>
            <style>{STYLES}</style>

            <div className="cert-box dc-page">
              {/* ORNAMENTAL FRAME */}
              <div className="dc-orn dc-orn-top" />
              <div className="dc-orn dc-orn-bottom" />
              <div className="dc-orn dc-orn-left" />
              <div className="dc-orn dc-orn-right" />
              <div className="dc-frame-thin" />
              <div className="dc-frame-thick" />

              {/* WATERMARK */}
              <div className="dc-watermark">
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
              <div className="dc-header">
                <div className="dc-logo-wrap">
                  <img
                    className="dc-logo-img"
                    src={logoUrl}
                    alt="Church crest"
                    crossOrigin="anonymous"
                    onError={(e) => {
                      e.currentTarget.style.visibility = "hidden";
                    }}
                  />
                </div>
                <div className="dc-church">
                  <div className="dc-church-name">Malankara Orthodox</div>
                  <div className="dc-church-name">Syrian Church</div>
                </div>
                <div />
              </div>

              {/* TITLE */}
              <div className="dc-title-area">
                <div className="dc-banner-outer">
                  <div className="dc-banner-inner">
                    <span className="dc-banner-text">Death/Funeral Certificate</span>
                  </div>
                </div>
              </div>

              {/* CONTENT */}
              <div className="dc-content">
                {/* Sl. No. | Diocese / Parish | Reg. No. */}
                <div className="dc-top-block">
                  <div className="dc-slno-side">
                    <div className="dc-vert">
                      <span>Sl. No.</span>
                      <span>{slNo}</span>
                    </div>
                  </div>

                  <table className="dc-table">
                    <colgroup>
                      <col style={{ width: "19%" }} />
                      <col style={{ width: "81%" }} />
                    </colgroup>
                    <tbody>
                      <tr>
                        <td>Diocese</td>
                        <td className="val">{diocese}</td>
                      </tr>
                      <tr>
                        <td>Parish</td>
                        <td className="val">{church}</td>
                      </tr>
                    </tbody>
                  </table>

                  <div className="dc-regno-side">
                    <div className="dc-vert">
                      <span>Reg. No.</span>
                      <span>{regNo}</span>
                    </div>
                  </div>
                </div>

                <div className="dc-gap" />

                {/* MAIN DETAILS */}
                <table className="dc-table">
                  <colgroup>
                    <col style={{ width: "26.4%" }} />
                    <col style={{ width: "10.9%" }} />
                    <col style={{ width: "41.3%" }} />
                    <col style={{ width: "21.4%" }} />
                  </colgroup>
                  <tbody>
                    <tr className="name-row">
                      <td>Name</td>
                      <td className="val" colSpan={3}>{name}</td>
                    </tr>

                    <tr className="age-row">
                      <td>Age, Date of Birth</td>
                      <td className="age-cell">{age}</td>
                      <td>
                        <div className="dc-dob">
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

                <table className="dc-table dc-second">
                  <colgroup>
                    <col style={{ width: "28.4%" }} />
                    <col style={{ width: "71.6%" }} />
                  </colgroup>
                  <tbody>
                    <tr className="house-row">
                      <td className="house-lbl">House No. in the Church Register</td>
                      <td className="val">{houseNo}</td>
                    </tr>
                    <tr>
                      <td>Date of Death</td>
                      <td className="val">{diedRaw ? formatDate(diedRaw) : "N/A"}</td>
                    </tr>
                    <tr>
                      <td>Date of Funeral</td>
                      <td className="val">
                        {funeralRaw ? formatDate(funeralRaw) : "N/A"}
                      </td>
                    </tr>
                    <tr>
                      <td>Chief Celebrant</td>
                      <td className="val">
                        {celebrant === "N/A" ? celebrant : `Rev. Fr. ${celebrant}`}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              {/* CERTIFICATION */}
              <div className="dc-certify">
                I do hereby certify that the above is a true copy of an entry in the
                <br />
                Funeral Register maintained at this Parish.
              </div>

              {/* FOOTER */}
              <div className="dc-footer">
                <div className="dc-footer-left">
                  <div className="row">
                    <span className="k">Place :</span>
                    <span className="v">{clean(churchCity)}</span>
                  </div>
                  <div className="row">
                    <span className="k">Date :</span>
                    <span className="v">
                      {funeralRaw || diedRaw
                        ? formatDate(funeralRaw || diedRaw)
                        : "N/A"}
                    </span>
                  </div>
                </div>

                <div className="dc-footer-center">SEAL</div>

                <div className="dc-footer-right">
                  <div className="dc-sign">Name and Signature of Vicar</div>
                </div>
              </div>
            </div>
          </Box_ScrollWrap>
        );
      }}
    </CertificateShell>
  );
};

// Lets the fixed-size A4 page scroll sideways on small screens
const Box_ScrollWrap = ({ children }) => (
  <div style={{ overflowX: "auto", paddingBottom: 8 }}>{children}</div>
);

export default DeathCertificatePage;