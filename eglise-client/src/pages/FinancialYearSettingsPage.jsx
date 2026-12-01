
// src/pages/FinancialYearSettingsPage.jsx

import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Box,
  Button,
  Container,
  Flex,
  Heading,
  HStack,
  Icon,
  Text,
  VStack,
  Spinner,
} from "@chakra-ui/react";
import {
  LuHouse,
  LuArrowLeft,
  LuCalendarCheck,
  LuCalendarDays,
  LuBookOpen,
  LuShieldCheck,
  LuSettings,
  LuCircleCheck,
  LuInfo,
  LuSquarePen,
  LuChevronDown,
} from "react-icons/lu";

import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import { toaster } from "../components/ui/toaster";

import {
  listFinancialYears,
  createFinancialYear,
  updateFinancialYear,
} from "../api/registryServices";

// ============================================================
// THEME CONSTANTS
// ============================================================

const RED = "#E31B23";
const RED_HOVER = "#C4141B";
const RED_SOFT = "#FFF0F0";
const PINK = "#FDE9EC";
const BLUE = "#1D3FD8";
const NAVY = "#1C2B6B";
const MUTED = "#5F6F8F";
const BORDER = "#E3E8F0";
const INPUT_BORDER = "#C9D3E3";
const GREEN = "#1E9E3E";
const CHECK_BLUE = "#2B47C4";

const PREVIOUS_YEARS_ROUTE = "/financial-years";

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

// ============================================================
// HELPERS
// ============================================================

const formatDate = (iso) => {
  if (!iso) return "";

  const [y, m, d] = iso.split("-");

  if (!y || !m || !d) return "";

  return `${d} ${MONTHS[Number(m) - 1]} ${y}`;
};

const formatDateTime = (date) => {
  const h = date.getHours();
  const h12 = h % 12 || 12;
  const mm = String(date.getMinutes()).padStart(2, "0");

  return `${String(date.getDate()).padStart(2, "0")} ${
    MONTHS[date.getMonth()]
  } ${date.getFullYear()}, ${h12}:${mm} ${h >= 12 ? "PM" : "AM"}`;
};

const getErrorMessage = (error) => {
  const data = error?.response?.data;

  if (!data) {
    return error?.message || "Something went wrong.";
  }

  if (typeof data === "string") {
    return data;
  }

  if (data.detail) {
    return data.detail;
  }

  if (data.non_field_errors) {
    return Array.isArray(data.non_field_errors)
      ? data.non_field_errors.join(", ")
      : data.non_field_errors;
  }

  return Object.entries(data)
    .map(([field, messages]) => {
      const message = Array.isArray(messages)
        ? messages.join(", ")
        : String(messages);

      return `${field}: ${message}`;
    })
    .join("\n") || "Unable to save financial year.";
};

const EMPTY_FORM = {
  name: "",
  previous_year: "",
  start_date: "",
  end_date: "",
  description: "",
  is_active: true,
  is_current: true,
  carry_forward: true,
  backdated: false,
  lock: true,
};

const mapApiToForm = (year, previousYears = []) => {
  if (!year) {
    return {
      ...EMPTY_FORM,
      previous_year: previousYears[0]?.name || "",
    };
  }

  const previous = previousYears
    .filter((item) => item.end_date < year.start_date)
    .sort((a, b) => b.end_date.localeCompare(a.end_date))[0];

  return {
    name: year.name || "",
    previous_year: previous?.name || previousYears[0]?.name || "",
    start_date: year.start_date || "",
    end_date: year.end_date || "",
    description: year.description || "",
    is_active: Boolean(year.is_current && !year.is_closed),
    is_current: Boolean(year.is_current),
    carry_forward: Boolean(year.carry_forward_closing_balances),
    backdated: Boolean(year.allow_backdated_entries),
    lock: Boolean(year.lock_entries_after_closure),
  };
};

const mapFormToApi = (form) => ({
  name: form.name.trim(),
  start_date: form.start_date,
  end_date: form.end_date,
  description: form.description || "",
  is_current: Boolean(form.is_current),
  carry_forward_closing_balances: Boolean(form.carry_forward),
  allow_backdated_entries: Boolean(form.backdated),
  lock_entries_after_closure: Boolean(form.lock),
});

// ============================================================
// STYLE OBJECTS
// ============================================================

const inputStyle = {
  width: "100%",
  height: "34px",
  padding: "0 12px",
  fontSize: "13px",
  border: `1px solid ${INPUT_BORDER}`,
  borderRadius: "3px",
  outline: "none",
  color: NAVY,
  backgroundColor: "white",
};

const labelStyle = {
  fontSize: "12px",
  fontWeight: "500",
  marginBottom: "4px",
  display: "block",
  color: NAVY,
  lineHeight: "15px",
};

const Req = () => <span style={{ color: RED }}> *</span>;

// ============================================================
// REUSABLE COMPONENTS
// ============================================================

const Card = ({ children, ...rest }) => (
  <Box
    bg="white"
    border={`1px solid ${BORDER}`}
    borderRadius="4px"
    px="20px"
    py="12px"
    {...rest}
  >
    {children}
  </Box>
);

const CardHeader = ({ icon, title, subtitle }) => (
  <HStack gap={4} mb={2} align="center">
    <Flex
      w="44px"
      h="44px"
      borderRadius="full"
      bg={PINK}
      align="center"
      justify="center"
      flexShrink={0}
    >
      <Icon as={icon} boxSize={5} color={RED} />
    </Flex>

    <Box>
      <Text fontSize="17px" fontWeight="500" color={NAVY} lineHeight="1.2">
        {title}
      </Text>

      {subtitle && (
        <Text fontSize="11px" color={NAVY}>
          {subtitle}
        </Text>
      )}
    </Box>
  </HStack>
);

const Toggle = ({ checked, onChange, disabled = false }) => (
  <Box
    as="button"
    type="button"
    role="switch"
    aria-checked={checked}
    disabled={disabled}
    onClick={() => onChange(!checked)}
    w="44px"
    h="22px"
    borderRadius="full"
    bg={checked ? RED : "#D3D9E3"}
    position="relative"
    transition="background 0.2s"
    flexShrink={0}
    cursor={disabled ? "not-allowed" : "pointer"}
    opacity={disabled ? 0.6 : 1}
  >
    <Box
      position="absolute"
      top="2px"
      left={checked ? "24px" : "2px"}
      w="18px"
      h="18px"
      borderRadius="full"
      bg="white"
      transition="left 0.2s"
      boxShadow="0 1px 3px rgba(0,0,0,0.2)"
    />
  </Box>
);

const ControlRow = ({
  label,
  desc,
  checked,
  onChange,
  last,
  disabled = false,
}) => (
  <Flex
    justify="space-between"
    align="center"
    gap={4}
    minH="41px"
    py="4px"
    borderBottom={last ? "none" : `1px solid ${BORDER}`}
  >
    <Box>
      <Text fontSize="12px" fontWeight="600" color={NAVY} lineHeight="1.3">
        {label}
      </Text>

      <Text fontSize="11px" color={MUTED} lineHeight="1.3">
        {desc}
      </Text>
    </Box>

    <Toggle checked={checked} onChange={onChange} disabled={disabled} />
  </Flex>
);

const SelectField = ({ value, onChange, children, disabled = false }) => (
  <Box position="relative">
    <select
      value={value}
      onChange={onChange}
      disabled={disabled}
      style={{
        ...inputStyle,
        paddingRight: "34px",
        appearance: "none",
        WebkitAppearance: "none",
        MozAppearance: "none",
        cursor: disabled ? "not-allowed" : "pointer",
        backgroundColor: disabled ? "#F5F6F8" : "white",
      }}
    >
      {children}
    </select>

    <Icon
      as={LuChevronDown}
      position="absolute"
      right="12px"
      top="50%"
      transform="translateY(-50%)"
      boxSize={4}
      color={BLUE}
      pointerEvents="none"
    />
  </Box>
);

const DateField = ({ value, onChange, disabled = false }) => {
  const ref = useRef(null);

  return (
    <Box
      position="relative"
      h="34px"
      border={`1px solid ${INPUT_BORDER}`}
      borderRadius="3px"
      bg={disabled ? "#F5F6F8" : "white"}
    >
      <Flex align="center" justify="space-between" h="100%" px="12px">
        <Text fontSize="13px" color={NAVY}>
          {formatDate(value)}
        </Text>

        <Icon as={LuCalendarDays} boxSize={5} color={BLUE} />
      </Flex>

      <input
        ref={ref}
        type="date"
        value={value}
        disabled={disabled}
        onChange={onChange}
        onClick={() => {
          try {
            ref.current?.showPicker?.();
          } catch (e) {
            // Native date picker fallback.
          }
        }}
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          opacity: 0,
          cursor: disabled ? "not-allowed" : "pointer",
        }}
      />
    </Box>
  );
};

const BannerCell = ({ divider, children, ...rest }) => (
  <Flex align="center" position="relative" minH="82px" {...rest}>
    {divider && (
      <Box
        display={{ base: "none", lg: "block" }}
        position="absolute"
        left="0"
        top="50%"
        transform="translateY(-50%)"
        w="1px"
        h="28px"
        bg={BORDER}
      />
    )}

    {children}
  </Flex>
);

const InfoRow = ({ label, value, valueColor = NAVY, last }) => (
  <Flex
    justify="space-between"
    align="center"
    minH="26px"
    borderBottom={last ? "none" : `1px solid ${BORDER}`}
    fontSize="12px"
    gap={3}
  >
    <Text color={NAVY}>{label}</Text>

    <Text color={valueColor} textAlign="right">
      {value || "Not available"}
    </Text>
  </Flex>
);

// ============================================================
// PAGE
// ============================================================

const FinancialYearSettingsPage = () => {
  const navigate = useNavigate();

  const [formData, setFormData] = useState(EMPTY_FORM);
  const [saved, setSaved] = useState(null);

  const [financialYears, setFinancialYears] = useState([]);
  const [currentYearId, setCurrentYearId] = useState(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const set = (patch) => {
    setFormData((prev) => ({ ...prev, ...patch }));
  };

  const goToPreviousYears = () => navigate(PREVIOUS_YEARS_ROUTE);
  const goToDashboard = () => navigate("/dashboard");

  // ==========================================================
  // LOAD FINANCIAL YEARS
  // ==========================================================

  useEffect(() => {
    let mounted = true;

    const fetchFinancialYears = async () => {
      try {
        setLoading(true);

        const res = await listFinancialYears();

console.log("FINANCIAL YEAR API RESPONSE:", res?.data);

const data = Array.isArray(res?.data)
  ? res.data
  : Array.isArray(res?.data?.results)
  ? res.data.results
  : [];

        if (!mounted) return;

        const current = data.find((year) => year.is_current) || null;

        const previousYears = data
          .filter((year) => !year.is_current)
          .sort((a, b) => b.start_date.localeCompare(a.start_date));

        setFinancialYears(data);
        setCurrentYearId(current?.id || null);

        const mapped = mapApiToForm(current, previousYears);

        setFormData(mapped);

        setSaved(
          current
            ? {
                ...mapped,
                id: current.id,
                is_closed: current.is_closed,
                is_current: current.is_current,
                set_by: current.set_by,
                updated_at:
                  current.last_updated ||
                  current.updated_at ||
                  "",
              }
            : null
        );
      } catch (error) {
        console.error("Financial year loading error:", error);

        if (mounted) {
          toaster.create({
            title: "Failed to load financial years",
            description: getErrorMessage(error),
            type: "error",
          });
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    };

    fetchFinancialYears();

    return () => {
      mounted = false;
    };
  }, []);

  // ==========================================================
  // SAVE FINANCIAL YEAR
  // ==========================================================

  const handleSave = async () => {
    if (saving) return;

    if (!formData.name.trim()) {
      toaster.create({
        title: "Financial Year Name is required",
        type: "error",
      });
      return;
    }

    if (!formData.start_date || !formData.end_date) {
      toaster.create({
        title: "Start Date and End Date are required",
        type: "error",
      });
      return;
    }

    if (formData.start_date >= formData.end_date) {
      toaster.create({
        title: "Start Date must be before End Date",
        type: "error",
      });
      return;
    }

    if (saved?.is_closed) {
      toaster.create({
        title: "This financial year is closed",
        description: "A closed financial year cannot be modified.",
        type: "error",
      });
      return;
    }

    try {
      setSaving(true);

      const payload = mapFormToApi(formData);

      let response;

      if (currentYearId) {
        response = await updateFinancialYear(currentYearId, payload);
      } else {
        response = await createFinancialYear(payload);
      }

      const savedYear = response?.data;

      if (!savedYear?.id) {
        throw new Error("The server did not return the saved financial year.");
      }

      const previousYears = financialYears
        .filter((year) => year.id !== savedYear.id && !year.is_current);

      const mapped = mapApiToForm(savedYear, previousYears);

      setFormData(mapped);
      setCurrentYearId(savedYear.id);

      setSaved({
        ...mapped,
        id: savedYear.id,
        is_closed: savedYear.is_closed,
        is_current: savedYear.is_current,
        set_by: savedYear.set_by,
        updated_at:
          savedYear.last_updated ||
          savedYear.updated_at ||
          formatDateTime(new Date()),
      });

      setFinancialYears((prev) => {
        const withoutSaved = prev.filter((year) => year.id !== savedYear.id);

        return [savedYear, ...withoutSaved].sort((a, b) =>
          b.start_date.localeCompare(a.start_date)
        );
      });

      toaster.create({
        title: currentYearId
          ? "Financial year updated successfully"
          : "Financial year created successfully",
        type: "success",
      });
    } catch (error) {
      console.error("Financial year save error:", error);

      toaster.create({
        title: "Unable to save financial year",
        description: getErrorMessage(error),
        type: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  // ==========================================================
  // DERIVED VALUES
  // ==========================================================

  const savedPeriod = saved
    ? `${formatDate(saved.start_date)} – ${formatDate(saved.end_date)}`
    : "Not configured";

  const isActive = Boolean(saved?.is_current && !saved?.is_closed);
  const isClosed = Boolean(saved?.is_closed);
  const isReadOnly = loading || saving || isClosed;

  const previousYearOptions = financialYears
    .filter((year) => !year.is_current && year.id !== currentYearId)
    .sort((a, b) => b.start_date.localeCompare(a.start_date));

  // ==========================================================
  // LOADING SCREEN
  // ==========================================================

  if (loading) {
    return (
      <Box minH="100vh" bg="white" display="flex" flexDirection="column">
        <Navbar />

        <Flex flex="1" align="center" justify="center" direction="column" gap={3}>
          <Spinner size="xl" color={RED} />

          <Text color={NAVY} fontSize="14px">
            Loading financial year settings...
          </Text>
        </Flex>

        <Footer />
      </Box>
    );
  }

  // ==========================================================
  // MAIN PAGE
  // ==========================================================

  return (
    <Box minH="100vh" bg="white" display="flex" flexDirection="column">
      <Navbar />

      <Container maxW="100%" px={{ base: 4, md: "27px" }} py={5} flex="1">
        {/* Breadcrumb */}

        <HStack gap={3} mb={3} fontSize="15px" color={BLUE}>
          <Icon as={LuHouse} boxSize={5} />

          <Text cursor="pointer" onClick={goToDashboard}>
            Home
          </Text>

          <Text color={MUTED}>/</Text>

          <Text cursor="pointer" onClick={() => navigate("/settings")}>
            Settings
          </Text>

          <Text color={MUTED}>/</Text>

          <Text>Financial Year</Text>
        </HStack>

        {/* Header */}

        <Flex justify="space-between" align="flex-start" gap={4} mb={3}>
          <Box>
            <Text fontSize="14px" color={RED} letterSpacing="0.2px" lineHeight="1.3">
              FINANCIAL SETTINGS
            </Text>

            <Heading
              color={BLUE}
              fontSize={{ base: "22px", md: "28px" }}
              fontWeight="600"
              lineHeight="1.2"
              mb="2px"
            >
              Financial Year Settings
            </Heading>

            <Text color={BLUE} fontSize="13px">
              Configure the accounting period used for transactions and financial reports.
            </Text>
          </Box>

          <Button
            variant="outline"
            bg="white"
            borderColor={RED}
            color={RED}
            h="42px"
            w="106px"
            borderRadius="4px"
            fontSize="14px"
            fontWeight="500"
            onClick={goToPreviousYears}
            _hover={{ bg: RED_SOFT }}
          >
            <Icon as={LuArrowLeft} boxSize={5} />
            Back
          </Button>
        </Flex>

        {/* Current Year Banner */}

        <Box
          bg="white"
          border={`1px solid ${BORDER}`}
          borderRadius="4px"
          mb="12px"
          display="grid"
          gridTemplateColumns={{ base: "1fr", lg: "416px 138px 205px 1fr" }}
        >
          <BannerCell pl="20px" gap={4} py={2}>
            <Flex
              w="66px"
              h="66px"
              borderRadius="full"
              bg={PINK}
              align="center"
              justify="center"
              flexShrink={0}
            >
              <Icon as={LuCalendarCheck} boxSize={7} color={RED} />
            </Flex>

            <Box>
              <Text fontSize="14px" color={NAVY} lineHeight="1.2">
                Current Financial Year
              </Text>

              <Text fontSize="26px" fontWeight="700" color={BLUE} lineHeight="1.15">
                {saved?.name || "Not configured"}
              </Text>

              <Text fontSize="13px" color={MUTED} lineHeight="1.3">
                {savedPeriod}
              </Text>
            </Box>
          </BannerCell>

          <BannerCell divider justify="center" gap={3}>
            <Box
              w="14px"
              h="14px"
              borderRadius="full"
              bg={isClosed ? MUTED : isActive ? GREEN : MUTED}
            />

            <Text fontSize="14px" color={isActive ? GREEN : MUTED}>
              {isClosed ? "Closed" : isActive ? "Active" : "Inactive"}
            </Text>
          </BannerCell>

          <BannerCell divider justify="center">
            <HStack
              gap={3}
              px={4}
              h="30px"
              border={`1px solid ${isClosed ? MUTED : GREEN}`}
              borderRadius="3px"
              color={isClosed ? MUTED : GREEN}
              bg="white"
            >
              <Icon as={LuBookOpen} boxSize={5} />

              <Text fontSize="14px">
                {isClosed ? "Books Closed" : "Books Open"}
              </Text>
            </HStack>
          </BannerCell>

          <BannerCell divider pl="30px" gap={3}>
            {saved?.is_current && (
              <>
                <Icon as={LuShieldCheck} boxSize={6} color={NAVY} />

                <Text fontSize="14px" color={NAVY}>
                  Current Year
                </Text>
              </>
            )}
          </BannerCell>
        </Box>

        {/* Main Grid */}

        <Box
          display="grid"
          gridTemplateColumns={{ base: "1fr", lg: "1.565fr 1fr" }}
          gap="26px"
          alignItems="start"
        >
          {/* LEFT COLUMN */}

          <VStack gap="10px" align="stretch">
            {/* Financial Year Details */}

            <Card pb="14px">
              <CardHeader
                icon={LuCalendarCheck}
                title="Financial Year Details"
                subtitle="Define the accounting period and status."
              />

              <Box
                display="grid"
                gridTemplateColumns={{ base: "1fr", md: "1fr 1fr" }}
                columnGap="40px"
                rowGap="8px"
              >
                <Box>
                  <label style={labelStyle}>
                    Financial Year Name<Req />
                  </label>

                  <input
                    style={inputStyle}
                    placeholder="e.g. 2026 – 2027"
                    value={formData.name}
                    disabled={isReadOnly}
                    onChange={(e) => set({ name: e.target.value })}
                  />
                </Box>

                <Box>
                  <label style={labelStyle}>Previous Financial Year</label>

                  <SelectField
                    value={formData.previous_year}
                    disabled={true}
                    onChange={(e) => set({ previous_year: e.target.value })}
                  >
                    <option value="">No previous year</option>

                    {previousYearOptions.map((year) => (
                      <option key={year.id} value={year.name}>
                        {year.name}
                      </option>
                    ))}
                  </SelectField>
                </Box>

                <Box>
                  <label style={labelStyle}>
                    Start Date<Req />
                  </label>

                  <DateField
                    value={formData.start_date}
                    disabled={isReadOnly}
                    onChange={(e) => set({ start_date: e.target.value })}
                  />
                </Box>

                <Box>
                  <label style={labelStyle}>
                    End Date<Req />
                  </label>

                  <DateField
                    value={formData.end_date}
                    disabled={isReadOnly}
                    onChange={(e) => set({ end_date: e.target.value })}
                  />
                </Box>
              </Box>

              <HStack gap="24px" mt="14px" mb="10px">
                <Text fontSize="12px" fontWeight="500" color={NAVY} w="53px">
                  Status
                </Text>

                <Box
                  px={3}
                  py="3px"
                  borderRadius="3px"
                  bg={isActive ? "#E8F7EC" : "#F1F3F6"}
                  color={isActive ? GREEN : MUTED}
                  fontSize="12px"
                >
                  {isClosed ? "Closed" : isActive ? "Active" : "Not Current"}
                </Box>
              </HStack>

              <Box>
                <label style={labelStyle}>Description</label>

                <input
                  style={{ ...inputStyle, height: "38px" }}
                  placeholder="Financial year for parish accounts and reports."
                  value={formData.description}
                  disabled={isReadOnly}
                  onChange={(e) => set({ description: e.target.value })}
                />
              </Box>
            </Card>

            {/* Financial Controls */}

            <Card pb="14px">
              <HStack gap={4} mb={1}>
                <Flex
                  w="44px"
                  h="44px"
                  borderRadius="full"
                  bg={PINK}
                  align="center"
                  justify="center"
                  flexShrink={0}
                >
                  <Icon as={LuSettings} boxSize={5} color={RED} />
                </Flex>

                <Text fontSize="17px" fontWeight="500" color={NAVY}>
                  Financial Controls
                </Text>
              </HStack>

              <VStack align="stretch" gap={0}>
                <ControlRow
                  label="Set as Current Financial Year"
                  desc="Use this period by default for new transactions and reports."
                  checked={formData.is_current}
                  onChange={(v) => set({ is_current: v })}
                  disabled={isReadOnly}
                />

                <ControlRow
                  label="Carry Forward Closing Balances"
                  desc="Create opening balances from the previous financial year."
                  checked={formData.carry_forward}
                  onChange={(v) => set({ carry_forward: v })}
                  disabled={isReadOnly}
                />

                <ControlRow
                  label="Allow Backdated Entries"
                  desc="Permit entries before the current transaction date."
                  checked={formData.backdated}
                  onChange={(v) => set({ backdated: v })}
                  disabled={isReadOnly}
                />

                <ControlRow
                  label="Lock Entries After Year Closure"
                  desc="Prevent modification of transactions after the year is closed."
                  checked={formData.lock}
                  onChange={(v) => set({ lock: v })}
                  disabled={isReadOnly}
                  last
                />
              </VStack>

              {isClosed && (
                <Text fontSize="12px" color={RED} mt={3}>
                  This financial year is closed and cannot be edited.
                </Text>
              )}

              <Flex justify="flex-end" gap="14px" mt="8px">
                <Button
                  variant="outline"
                  bg="white"
                  borderColor={RED}
                  color={RED}
                  h="40px"
                  w="136px"
                  borderRadius="3px"
                  fontSize="14px"
                  fontWeight="500"
                  _hover={{ bg: RED_SOFT }}
                  onClick={goToPreviousYears}
                >
                  Cancel
                </Button>

                <Button
                  bg={RED}
                  color="white"
                  h="40px"
                  w="200px"
                  borderRadius="3px"
                  fontSize="14px"
                  fontWeight="500"
                  _hover={{ bg: RED_HOVER }}
                  onClick={handleSave}
                  loading={saving}
                  disabled={saving || loading || isClosed}
                >
                  <Icon as={LuCalendarCheck} boxSize={5} />

                  {saving
                    ? "Saving..."
                    : currentYearId
                    ? "Update Financial Year"
                    : "Save Financial Year"}
                </Button>
              </Flex>
            </Card>
          </VStack>

          {/* RIGHT COLUMN */}

          <VStack gap="10px" align="stretch">
            {/* Current Configuration */}

            <Card pb="14px">
              <CardHeader
                icon={LuCalendarCheck}
                title="Current Configuration"
              />

              <VStack align="stretch" gap={0}>
                <InfoRow
                  label="Financial Year"
                  value={saved?.name || "Not configured"}
                />

                <InfoRow
                  label="Accounting Period"
                  value={savedPeriod}
                />

                <InfoRow
                  label="Books Status"
                  value={isClosed ? "Closed" : "Open"}
                  valueColor={isClosed ? MUTED : GREEN}
                />

                <InfoRow
                  label="Set By"
                  value={saved?.set_by || "Not available"}
                />

                <InfoRow
                  label="Last Updated"
                  value={saved?.updated_at || "Not available"}
                  last
                />
              </VStack>
            </Card>

            {/* Validation Rules */}

            <Card pb="14px">
              <CardHeader
                icon={LuShieldCheck}
                title="Validation Rules"
              />

              <VStack align="start" gap="6px" ml="12px">
                {[
                  "Start Date must be before End Date",
                  "Financial years cannot overlap",
                  "Only one financial year can be current",
                  "Closed years cannot accept new entries",
                ].map((rule) => (
                  <HStack key={rule} gap={3}>
                    <Icon
                      as={LuCircleCheck}
                      boxSize="18px"
                      color={CHECK_BLUE}
                    />

                    <Text fontSize="12px" color={NAVY}>
                      {rule}
                    </Text>
                  </HStack>
                ))}
              </VStack>
            </Card>

            {/* Important Notice */}

            <Card pb="14px">
              <CardHeader icon={LuInfo} title="Important Notice" />

              <Text
                fontSize="12px"
                color={NAVY}
                lineHeight="1.5"
                maxW="440px"
                mb={3}
              >
                Changing the current financial year affects new vouchers,
                reports and default transaction dates.
              </Text>

              <Box
                bg={PINK}
                border="1px solid #F6C6CD"
                borderRadius="3px"
                px={4}
                py="6px"
              >
                <Text fontSize="12px" color={RED}>
                  Existing transactions and closed financial years will remain
                  unchanged.
                </Text>
              </Box>
            </Card>

            {/* Unsaved Changes */}

            <Card pb="14px">
              <CardHeader
                icon={LuSquarePen}
                title="Unsaved Changes"
              />

              <Text fontSize="12px" color={NAVY} ml="4px">
                Your changes will take effect only after you save the financial
                year.
              </Text>
            </Card>
          </VStack>
        </Box>
      </Container>

      <Footer />
    </Box>
  );
};

export default FinancialYearSettingsPage;
