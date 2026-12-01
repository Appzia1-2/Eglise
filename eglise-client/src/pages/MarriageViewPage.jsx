// src/pages/MarriageViewPage.jsx

import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  Badge,
  Box,
  Button,
  Center,
  Flex,
  Grid,
  Heading,
  HStack,
  Spinner,
  Text,
  VStack,
} from "@chakra-ui/react";

import {
  LuArrowLeft,
  LuArrowRight,
  LuBookOpen,
  LuCalendarDays,
  LuFileDown,
  LuGlobe,
  LuInfo,
  LuPencil,
  LuPrinter,
  LuUser,
  LuUsers,
} from "react-icons/lu";

import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import { getMarriage } from "../api/registryServices";

import MarriageRegisterPrintModal from "./MarriageRegisterPrintModal";

/* ============================================================
   COLORS
============================================================ */

const RED = "#D7191F";
const RED_DARK = "#B40000";
const NAVY = "#14245B";
const MUTED = "#68758F";
const BLUE = "#1E55B3";
const BORDER = "#E1E7F0";
const DIVIDER = "#E4E9F1";
const PINK = "#FDECEC";
const PINK_BORDER = "#F7CFCF";

/* ============================================================
   HELPERS
============================================================ */

const formatDate = (dateString) => {
  if (!dateString) return "—";
  const date = new Date(dateString);
  if (Number.isNaN(date.getTime())) return dateString;
  return date.toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
};

const getGroomName = (m) => m?.groom_member?.name || m?.groom_name || "—";
const getBrideName = (m) => m?.bride_member?.name || m?.bride_name || "—";

const getMarriageTypeLabel = (m) =>
  m?.marriage_type === "TRANSFER_BRIDE" ? "Transfer Marriage" : "Holy Matrimony";

const getBrideTypeLabel = (m) => {
  if (m?.marriage_type === "TRANSFER_BRIDE") return "Transfer Bride";
  if (m?.bride_member) return "Same Parish";
  return "Other Parish";
};

// "Joseph" -> "Joseph Family", "Joseph Family" stays as is
const withFamily = (name) => {
  if (!name || name === "—") return "—";
  return /family$/i.test(String(name).trim()) ? name : `${name} Family`;
};

/* ============================================================
   RINGS ICON (two rings + heart)
============================================================ */

const RingsIcon = ({ size = 64 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 64 64"
    fill="none"
    stroke={RED}
    strokeWidth="2.6"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <circle cx="24" cy="42" r="13" />
    <circle cx="40" cy="42" r="13" />
    <path d="M32 25 C32 25 24 20 24 14.5 C24 11.5 26 9.5 28.6 9.5 C30.3 9.5 31.5 10.5 32 11.6 C32.5 10.5 33.7 9.5 35.4 9.5 C38 9.5 40 11.5 40 14.5 C40 20 32 25 32 25 Z" />
  </svg>
);

/* ============================================================
   FIELD (label + value)
============================================================ */

const Field = ({ label, value, labelWidth = "135px", stacked = false }) => (
  <Flex
    direction={stacked ? "column" : "row"}
    align={stacked ? "flex-start" : "flex-start"}
    gap={stacked ? "6px" : "0"}
    minW="0"
  >
    <Text
      fontSize="12.5px"
      fontWeight="700"
      color={NAVY}
      minW={stacked ? "0" : labelWidth}
      flexShrink="0"
      lineHeight="1.4"
    >
      {label}
    </Text>
    <Text fontSize="14px" color={NAVY} lineHeight="1.4" minW="0" wordBreak="break-word">
      {value || value === 0 ? value : "—"}
    </Text>
  </Flex>
);

/* ============================================================
   SECTION CARD
============================================================ */

const SectionCard = ({ title, icon, children }) => (
  <Box
    bg="white"
    border="1px solid"
    borderColor={BORDER}
    borderRadius="8px"
    px={{ base: "16px", md: "16px" }}
    py="14px"
    width="100%"
  >
    <Flex align="center" gap="14px" mb="16px">
      <Center
        w="44px"
        h="44px"
        borderRadius="full"
        bg={PINK}
        border="1px solid"
        borderColor={PINK_BORDER}
        color={RED}
        flexShrink="0"
      >
        {icon}
      </Center>
      <Text color={NAVY} fontSize="18px" fontWeight="600">
        {title}
      </Text>
    </Flex>
    {children}
  </Box>
);

/* ============================================================
   COLUMN WRAPPER (with divider)
============================================================ */

const Col = ({ children, first, last, cols = 3 }) => (
  <Box
    pl={{ md: first ? "4px" : "28px" }}
    pr={{ md: last ? "0" : "28px" }}
    borderRight={{ md: last ? "none" : `1px solid ${DIVIDER}` }}
    borderTop={{ base: first ? "none" : `1px solid ${DIVIDER}`, md: "none" }}
    pt={{ base: first ? "0" : "12px", md: "0" }}
    mt={{ base: first ? "0" : "12px", md: "0" }}
    minW="0"
    gridColumn={{ md: cols === 2 ? "auto" : "auto" }}
  >
    <VStack align="stretch" gap="14px">
      {children}
    </VStack>
  </Box>
);

/* ============================================================
   MARRIAGE VIEW PAGE
============================================================ */

const MarriageViewPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();

  const [marriage, setMarriage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isPrintOpen, setIsPrintOpen] = useState(false);

  /* ---------------- FETCH ---------------- */

  useEffect(() => {
    fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const response = await getMarriage(id);
      setMarriage(response.data);
    } catch (error) {
      console.error("Error fetching marriage:", error);
      window.alert("Failed to load marriage details.");
      navigate("/marriage");
    } finally {
      setLoading(false);
    }
  };

  // Print and PDF both go through the print modal (it has Print + Download PDF)
  const openPrintModal = () => setIsPrintOpen(true);

  /* ---------------- LOADING ---------------- */

  if (loading) {
    return (
      <Box minH="100vh" display="flex" flexDirection="column" bg="white">
        <Navbar />
        <Center flex="1">
          <Spinner size="lg" color={RED} />
        </Center>
        <Footer />
      </Box>
    );
  }

  /* ---------------- NOT FOUND ---------------- */

  if (!marriage) {
    return (
      <Box minH="100vh" display="flex" flexDirection="column">
        <Navbar />
        <Center flex="1">
          <Text color={NAVY}>Marriage record not found.</Text>
        </Center>
        <Footer />
      </Box>
    );
  }

  /* ---------------- DATA ---------------- */

  const groomName = getGroomName(marriage);
  const brideName = getBrideName(marriage);
  const marriageType = getMarriageTypeLabel(marriage);
  const brideType = getBrideTypeLabel(marriage);
  const isTransfer = marriage?.marriage_type === "TRANSFER_BRIDE";

  const groomFamily = withFamily(
    marriage?.groom_family_name ||
      marriage?.groom_member?.family?.family_name ||
      marriage?.family?.family_name ||
      marriage?.family_name ||
      "—"
  );

  const brideFamily = withFamily(
    marriage?.bride_family_name ||
      marriage?.bride_member?.family?.family_name ||
      "—"
  );

  const registerNo = marriage?.register_number || "—";

  const updatedBy =
    marriage?.updated_by_name ||
    marriage?.updated_by?.name ||
    marriage?.updated_by_username ||
    "";

  const updatedLabel = marriage?.updated_at
    ? `Last updated ${formatDate(marriage.updated_at)}${
        updatedBy ? ` by ${updatedBy}` : ""
      }`
    : "Last updated —";

  const ghostBtn = {
    h: "42px",
    px: "22px",
    bg: "white",
    color: RED,
    border: "1px solid",
    borderColor: RED,
    borderRadius: "6px",
    fontSize: "13px",
    fontWeight: "500",
    _hover: { bg: "#FFF8F8" },
  };

  return (
    <Box minH="100vh" display="flex" flexDirection="column" bg="white">
      <Navbar />

      <Box
        flex="1"
        px={{ base: "18px", sm: "24px", md: "30px", lg: "32px" }}
        pt={{ base: "16px", md: "18px" }}
        pb="22px"
      >
        <Box maxW="1680px" mx="auto" width="100%">
          {/* BREADCRUMB */}
          <Flex align="center" gap="10px" mb="14px" fontSize="12.5px" flexWrap="wrap">
            <Text color={BLUE} cursor="pointer" onClick={() => navigate("/marriage")}>
              Masters
            </Text>
            <Text color={BLUE}>/</Text>
            <Text color={BLUE} cursor="pointer" onClick={() => navigate("/marriage")}>
              Marriage Register
            </Text>
            <Text color={BLUE}>/</Text>
            <Text color={BLUE}>{registerNo}</Text>
            <Text color={BLUE}>/</Text>
            <Text color={BLUE}>Details</Text>
          </Flex>

          {/* PAGE HEADER */}
          <Flex
            justify="space-between"
            align={{ base: "flex-start", md: "flex-start" }}
            gap="15px"
            mb="16px"
            flexDirection={{ base: "column", md: "row" }}
          >
            <Box>
              <Text
                color={RED}
                fontSize="12px"
                fontWeight="500"
                letterSpacing="0.2px"
                textTransform="uppercase"
              >
                Marriage Registration
              </Text>
              <Heading
                color={NAVY}
                fontSize={{ base: "26px", md: "30px" }}
                lineHeight="1.15"
                fontWeight="700"
                mt="2px"
              >
                Marriage Details
              </Heading>
              <Text color={MUTED} fontSize="12.5px" mt="6px">
                View marriage, couple and ceremony information.
              </Text>
            </Box>

            <HStack gap="12px" flexWrap="wrap">
              <Button {...ghostBtn} onClick={() => navigate("/marriage")}>
                <LuArrowLeft size={18} />
                <Text ml="8px">Back</Text>
              </Button>

              <Button {...ghostBtn} onClick={openPrintModal}>
                <LuPrinter size={18} />
                <Text ml="8px">Print</Text>
              </Button>

              <Button {...ghostBtn} onClick={openPrintModal}>
                <LuFileDown size={18} />
                <Text ml="8px">Generate PDF</Text>
              </Button>

              <Button
                h="42px"
                px="24px"
                bg={RED}
                color="white"
                borderRadius="6px"
                fontSize="13px"
                fontWeight="500"
                onClick={() => navigate(`/marriage/${id}/edit`)}
                _hover={{ bg: RED_DARK }}
              >
                <LuPencil size={18} />
                <Text ml="8px">Edit Marriage</Text>
              </Button>
            </HStack>
          </Flex>

          {/* MAIN TWO COLUMN AREA */}
          <Grid
            templateColumns={{ base: "1fr", lg: "400px 1fr" }}
            gap="14px"
            alignItems="start"
          >
            {/* LEFT PROFILE CARD */}
            <Box
              bg="white"
              border="1px solid"
              borderColor={BORDER}
              borderRadius="8px"
              px="30px"
              py="20px"
            >
              <VStack gap="10px" align="center">
                <Center
                  w="122px"
                  h="122px"
                  borderRadius="full"
                  bg={PINK}
                  border="1px solid"
                  borderColor={PINK_BORDER}
                >
                  <RingsIcon size={70} />
                </Center>

                <Heading
                  color={NAVY}
                  fontSize="22px"
                  lineHeight="1.25"
                  fontWeight="700"
                  textAlign="center"
                  mt="8px"
                >
                  {groomName} & {brideName}
                </Heading>

                <Flex
                  align="center"
                  justify="center"
                  gap="10px"
                  color="#62708B"
                  fontSize="14px"
                  flexWrap="wrap"
                >
                  <Text>Marriage No.</Text>
                  <Text>•</Text>
                  <Text>{registerNo}</Text>
                </Flex>

                <HStack gap="10px" mt="4px">
                  <Badge
                    px="14px"
                    py="6px"
                    bg={PINK}
                    border="1px solid"
                    borderColor={PINK_BORDER}
                    color={RED}
                    borderRadius="5px"
                    fontSize="13px"
                    fontWeight="500"
                    textTransform="none"
                  >
                    {brideType}
                  </Badge>

                  <Badge
                    display="inline-flex"
                    alignItems="center"
                    gap="8px"
                    px="14px"
                    py="6px"
                    bg="#E9F8ED"
                    border="1px solid"
                    borderColor="#B9E7C4"
                    color="#25813B"
                    borderRadius="5px"
                    fontSize="13px"
                    fontWeight="500"
                    textTransform="none"
                  >
                    <Box w="11px" h="11px" borderRadius="full" bg="#16A34A" />
                    Active
                  </Badge>
                </HStack>

                <Flex align="center" gap="12px" color={NAVY} mt="10px">
                  <LuCalendarDays size={24} />
                  <Text fontSize="15px">{formatDate(marriage?.date)}</Text>
                </Flex>
              </VStack>

              <Box h="1px" bg={DIVIDER} my="20px" mx="6px" />

              {/* LINKED FAMILIES */}
              <Flex align="center" gap="14px" mb="14px">
                <Center
                  w="44px"
                  h="44px"
                  borderRadius="full"
                  bg={PINK}
                  border="1px solid"
                  borderColor={PINK_BORDER}
                  color={RED}
                  flexShrink="0"
                >
                  <LuUsers size={22} />
                </Center>
                <Text color={NAVY} fontSize="18px" fontWeight="600">
                  Linked Families
                </Text>
              </Flex>

              <VStack align="stretch" gap="14px" pl="4px">
                <Field label="Groom Family" value={groomFamily} labelWidth="138px" />
                <Field label="Bride Family" value={brideFamily} labelWidth="138px" />
              </VStack>

              <Flex
                as="button"
                align="center"
                gap="10px"
                color={RED}
                fontSize="15px"
                mt="22px"
                ml="4px"
                onClick={() => navigate("/marriage")}
                _hover={{ textDecoration: "underline" }}
              >
                <Text>View Register</Text>
                <LuArrowRight size={18} />
              </Flex>
            </Box>

            {/* RIGHT CONTENT */}
            <VStack align="stretch" gap="14px">
              {/* MARRIAGE INFORMATION */}
              <SectionCard title="Marriage Information" icon={<LuUser size={22} />}>
                <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="0">
                  <Col first>
                    <Field label="Marriage Type" value={marriageType} labelWidth="135px" />
                    <Field
                      label="Marriage Date"
                      value={formatDate(marriage?.date)}
                      labelWidth="135px"
                    />
                    <Field label="Bride Type" value={brideType} labelWidth="135px" />
                  </Col>

                  <Col>
                    <Field label="Groom's Family" value={groomFamily} labelWidth="160px" />
                    <Field label="Groom Name" value={groomName} labelWidth="160px" />
                    {isTransfer && (
                      <Field
                        label="Confession Date"
                        value={
                          marriage?.groom_confession_date
                            ? formatDate(marriage.groom_confession_date)
                            : "—"
                        }
                        labelWidth="160px"
                      />
                    )}
                    {isTransfer && (
                      <Field
                        label="Groom Phone"
                        value={marriage?.groom_phone || "—"}
                        labelWidth="160px"
                      />
                    )}
                  </Col>

                  <Col last>
                    <Field label="Bride's Family" value={brideFamily} labelWidth="145px" />
                    <Field label="Bride Name" value={brideName} labelWidth="145px" />
                    {isTransfer && (
                      <Field
                        label="Confession Date"
                        value={
                          marriage?.bride_confession_date
                            ? formatDate(marriage.bride_confession_date)
                            : "—"
                        }
                        labelWidth="145px"
                      />
                    )}
                    {isTransfer && (
                      <Field
                        label="Bride Phone"
                        value={marriage?.bride_phone || "—"}
                        labelWidth="145px"
                      />
                    )}
                    {isTransfer && (
                      <Field
                        label="Transfer To"
                        value={marriage?.transfer_to || "—"}
                        labelWidth="145px"
                      />
                    )}
                  </Col>
                </Grid>
              </SectionCard>

              {/* NATIONALITY & WITNESSES */}
              <SectionCard title="Nationality & Witnesses" icon={<LuGlobe size={22} />}>
                <Grid templateColumns={{ base: "1fr", md: "1fr 1fr" }} gap="0">
                  <Col first cols={2}>
                    <Field
                      label="Groom Nationality"
                      value={marriage?.groom_nationality || "—"}
                      labelWidth="180px"
                    />
                    <Field
                      label="Bride Nationality"
                      value={marriage?.bride_nationality || "—"}
                      labelWidth="180px"
                    />
                  </Col>

                  <Col last cols={2}>
                    <Field
                      label="Groom Side Witness"
                      value={marriage?.witness_groom_side || "—"}
                      labelWidth="236px"
                    />
                    <Field
                      label="Bride Side Witness"
                      value={marriage?.witness_bride_side || "—"}
                      labelWidth="236px"
                    />
                  </Col>
                </Grid>
              </SectionCard>

              {/* CEREMONY & REMARKS */}
              <SectionCard title="Ceremony & Remarks" icon={<LuBookOpen size={22} />}>
                <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="0">
                  <Col first>
                    <Field
                      label="Minister of Marriage"
                      value={marriage?.minister_of_marriage || "—"}
                      labelWidth="180px"
                    />
                  </Col>

                  <Col>
                    <Field
                      label="Other Priests"
                      value={marriage?.other_priests || "—"}
                      stacked
                    />
                  </Col>

                  <Col last>
                    <Field
                      label="Remarks"
                      value={marriage?.remarks || "—"}
                      labelWidth="90px"
                    />
                  </Col>
                </Grid>
              </SectionCard>
            </VStack>
          </Grid>

          {/* RECORD INFORMATION */}
          <Box
            mt="18px"
            bg="white"
            border="1px solid"
            borderColor={BORDER}
            borderRadius="8px"
            px="24px"
            py="18px"
          >
            <Grid
              templateColumns={{ base: "1fr", md: "1fr 1fr 1fr" }}
              alignItems="center"
              gap="14px"
            >
              <Flex align="center" gap="22px">
                <Box color={BLUE}>
                  <LuInfo size={34} />
                </Box>
                <Text fontSize="15px" fontWeight="600" color={NAVY}>
                  Record Information
                </Text>
              </Flex>

              <Flex
                align="center"
                gap="16px"
                borderLeft={{ md: `1px solid ${DIVIDER}` }}
                pl={{ md: "60px" }}
              >
                <Box color={NAVY}>
                  <LuCalendarDays size={26} />
                </Box>
                <Text fontSize="14px" color={NAVY}>
                  Created on {marriage?.created_at ? formatDate(marriage.created_at) : "—"}
                </Text>
              </Flex>

              <Flex
                align="center"
                gap="16px"
                borderLeft={{ md: `1px solid ${DIVIDER}` }}
                pl={{ md: "60px" }}
              >
                <Box color={NAVY}>
                  <LuUser size={26} />
                </Box>
                <Text fontSize="14px" color={NAVY}>
                  {updatedLabel}
                </Text>
              </Flex>
            </Grid>
          </Box>
        </Box>
      </Box>

      <MarriageRegisterPrintModal
        isOpen={isPrintOpen}
        onClose={() => setIsPrintOpen(false)}
        marriage={marriage}
      />

      <Footer />
    </Box>
  );
};

export default MarriageViewPage;