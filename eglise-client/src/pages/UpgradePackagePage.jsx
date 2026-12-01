
import React, { useEffect, useState } from "react";
import {
  Box,
  Container,
  Heading,
  Text,
  VStack,
  HStack,
  SimpleGrid,
  Icon,
  Circle,
  Flex,
  Skeleton,
  Badge,
  Button,
  Input,
  Textarea,
  Field,
  Checkbox,
  Separator,
} from "@chakra-ui/react";
import {
  LuHouse,
  LuArrowLeft,
  LuPackage,
  LuCircleCheck,
  LuCalendar,
  LuArrowRight,
  LuTriangleAlert,
} from "react-icons/lu";
import { useNavigate } from "react-router-dom";

import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import { toaster } from "../components/ui/toaster";
import { getChurchDashboard } from "../api/churchServices";
import {
  listAvailablePackages,
  createUpgradeEnquiry,
} from "../api/registryServices";

const CHURCH_INFO_ROUTE = "/church-info";

const MONTHLY = "MONTHLY";
const YEARLY = "YEARLY";

const getCycleMonths = (cycle) =>
  String(cycle || YEARLY).toUpperCase() === MONTHLY ? 1 : 12;

const formatINR = (value) =>
  `₹${Number(value || 0).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;

const getPackageRate = (pkg, cycle) =>
  Number(
    cycle === MONTHLY
      ? pkg?.rate_per_member_monthly || 0
      : pkg?.rate_per_member_yearly || 0
  );

const calculatePeriodAmount = (rate, capacity, cycle) => {
  const months = getCycleMonths(cycle);
  return Number(rate || 0) * Number(capacity || 0) * months;
};

const UpgradePackagePage = () => {
  const navigate = useNavigate();

  const [churchData, setChurchData] = useState(null);
  const [packages, setPackages] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedPackage, setSelectedPackage] = useState(null);
  const [billingCycle, setBillingCycle] = useState(YEARLY);

  const [form, setForm] = useState({
    contactPerson: "",
    mobile: "",
    email: "",
    expectedMembers: "",
    preferredContact: "Phone Call",
    preferredDate: "",
    requirements: "",
    agreed: false,
  });

  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    const loadData = async () => {
      setIsLoading(true);

      try {
        const [dashRes, pkgRes] = await Promise.all([
          getChurchDashboard(),
          listAvailablePackages(),
        ]);

        const dashData = dashRes?.data || {};
        setChurchData(dashData);

        const subInfo = dashData.subscription;

        if (
          subInfo?.is_expired === true ||
          subInfo?.status === "EXPIRED"
        ) {
          toaster.create({
            title: "Subscription expired",
            description:
              "Please renew your subscription before upgrading.",
            type: "warning",
          });

          navigate(CHURCH_INFO_ROUTE);
          return;
        }

        const currentCycle = String(
          subInfo?.billing_cycle || YEARLY
        ).toUpperCase();

        setBillingCycle(
          currentCycle === MONTHLY ? MONTHLY : YEARLY
        );

        setForm((prev) => ({
          ...prev,
          contactPerson: dashData.church?.vicar_name || "",
          email: dashData.church?.email || "",
          mobile: dashData.church?.phone || "",
          expectedMembers: String(
            dashData.members?.current_count || ""
          ),
        }));

        let pkgs =
          pkgRes?.data?.data ||
          pkgRes?.data?.results ||
          pkgRes?.data ||
          [];

        if (!Array.isArray(pkgs)) {
          pkgs = [];
        }

        const currentPkgId = subInfo?.package_id;

        if (currentPkgId) {
          pkgs = pkgs.filter(
            (pkg) => Number(pkg.id) !== Number(currentPkgId)
          );
        }

        setPackages(pkgs);

        if (pkgs.length > 0) {
          setSelectedPackage(pkgs[0]);
        }
      } catch (error) {
        console.error("Failed to load upgrade data", error);

        toaster.create({
          title: "Error loading data",
          description: "Unable to load packages. Please try again.",
          type: "error",
        });
      } finally {
        setIsLoading(false);
      }
    };

    loadData();
  }, [navigate]);

  const handleFieldChange = (key, value) => {
    setForm((prev) => ({
      ...prev,
      [key]: value,
    }));
  };

  const handleSubmit = async () => {
    if (isExpired) {
      toaster.create({
        title: "Subscription expired",
        description: "Please renew before requesting an upgrade.",
        type: "warning",
      });
      return;
    }

    if (!selectedPackage) {
      toaster.create({
        title: "Please select a package",
        type: "warning",
      });
      return;
    }

    if (
      !form.contactPerson.trim() ||
      !form.mobile.trim() ||
      !form.email.trim()
    ) {
      toaster.create({
        title: "Contact details required",
        description:
          "Please enter the contact person, mobile number and email.",
        type: "warning",
      });
      return;
    }

    if (
      !form.expectedMembers ||
      Number(form.expectedMembers) <= 0
    ) {
      toaster.create({
        title: "Invalid member count",
        description: "Please enter the expected number of members.",
        type: "warning",
      });
      return;
    }

    if (!form.agreed) {
      toaster.create({
        title: "Please agree to the terms",
        type: "warning",
      });
      return;
    }

    setIsSubmitting(true);

    try {
      await createUpgradeEnquiry({
        package_id: selectedPackage.id,
        billing_cycle: billingCycle,
        contact_person: form.contactPerson,
        mobile: form.mobile,
        email: form.email,
        expected_members: Number(form.expectedMembers),
        preferred_contact: form.preferredContact,
        preferred_date: form.preferredDate || null,
        requirements: form.requirements,
      });

      toaster.create({
        title: "Upgrade Request Submitted",
        description:
          "Your request has been sent for admin review. The subscription will change only after approval and payment verification.",
        type: "success",
        duration: 6000,
      });

      navigate(CHURCH_INFO_ROUTE);
    } catch (err) {
      const msg =
        err?.response?.data?.detail ||
        err?.response?.data?.non_field_errors?.[0] ||
        "Failed to submit upgrade request.";

      toaster.create({
        title: "Submission Failed",
        description: msg,
        type: "error",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <Box minH="100vh" bg="#fcfcfc">
        <Navbar />
        <Container maxW="7xl" py={8}>
          <Skeleton height="40px" w="200px" mb={6} />
          <Skeleton height="120px" borderRadius="lg" mb={6} />
          <Skeleton height="400px" borderRadius="lg" />
        </Container>
        <Footer />
      </Box>
    );
  }

  const church = churchData?.church || {};
  const sub = churchData?.subscription || {};
  const members = churchData?.members || {};

  const currentMembers = Number(members?.current_count || 0);

  const allowedMembers = Number(
    sub?.capacity || sub?.member_limit || 0
  );

  const memberPct =
    allowedMembers > 0
      ? Math.min((currentMembers / allowedMembers) * 100, 100)
      : 0;

  const isExpired =
    sub?.is_expired === true ||
    sub?.status?.toUpperCase() === "EXPIRED" ||
    sub?.is_active === false;

  // --------------------------------------------------
  // SELECTED PACKAGE PRICING
  // --------------------------------------------------

  const selectedRate = getPackageRate(
    selectedPackage,
    billingCycle
  );

  const selectedCapacity = Number(
    selectedPackage?.member_limit || 0
  );

  const selectedBillingMonths = getCycleMonths(billingCycle);

  // MONTHLY = rate × capacity × 1
  // YEARLY  = rate × capacity × 12
  const estimatedBaseAmount = calculatePeriodAmount(
    selectedRate,
    selectedCapacity,
    billingCycle
  );

  // --------------------------------------------------
  // CURRENT SUBSCRIPTION PRICING
  // --------------------------------------------------

  const currentCycle = String(
    sub?.billing_cycle || YEARLY
  ).toUpperCase();

  const currentBillingMonths = getCycleMonths(currentCycle);

  const currentRate =
    currentCycle === MONTHLY
      ? Number(sub?.rate_per_member_monthly || 0)
      : Number(sub?.rate_per_member_yearly || 0);

  // Do not multiply the fallback amount because it may
  // already represent the complete subscription amount.
  const currentPeriodAmount =
    currentRate > 0
      ? calculatePeriodAmount(
          currentRate,
          allowedMembers,
          currentCycle
        )
      : Number(sub?.amount || 0);

  return (
    <Box
      minH="100vh"
      bg="#fcfcfc"
      display="flex"
      flexDirection="column"
    >
      <Navbar />

      <Box flex="1" py={6}>
        <Container maxW="7xl">
          {/* HEADER */}
          <Flex
            justify="space-between"
            align="center"
            mb={6}
            wrap="wrap"
            gap={4}
          >
            <HStack gap={4}>
              <Circle
                size="48px"
                bg="white"
                border="1px solid #e2e8f0"
                color="#ae2050"
              >
                <Icon as={LuHouse} boxSize={6} />
              </Circle>

              <Box>
                <Heading size="lg" color="#ae2050" fontWeight="700">
                  Upgrade Package
                </Heading>

                <Text fontSize="sm" color="gray.500">
                  Compare packages and request an upgrade for your church.
                </Text>
              </Box>
            </HStack>

            <Button
              variant="outline"
              color="#ae2050"
              borderColor="#ae2050"
              onClick={() => navigate(CHURCH_INFO_ROUTE)}
            >
              <Icon as={LuArrowLeft} mr={2} />
              Back to Subscription
            </Button>
          </Flex>

          {/* EXPIRED BANNER */}
          {isExpired && (
            <Flex
              align="center"
              gap={3}
              bg="red.50"
              border="1px solid"
              borderColor="red.200"
              color="red.700"
              borderRadius="lg"
              p={4}
              mb={6}
            >
              <Icon as={LuTriangleAlert} boxSize={5} />

              <Text fontSize="sm" fontWeight="500">
                Your subscription has expired. Please renew it before
                requesting an upgrade.
              </Text>
            </Flex>
          )}

          {/* CURRENT PLAN BAR */}
          <Box
            border="1px solid #e2e8f0"
            borderRadius="xl"
            bg="white"
            p={5}
            mb={6}
            boxShadow="sm"
          >
            <Flex
              justify="space-between"
              align="center"
              wrap="wrap"
              gap={6}
            >
              <HStack gap={4}>
                <Circle
                  size="50px"
                  bg="#fdf2f6"
                  color="#ae2050"
                >
                  <Icon as={LuPackage} boxSize={6} />
                </Circle>

                <Box>
                  <Text fontSize="xs" color="gray.500">
                    Current Plan
                  </Text>

                  <HStack>
                    <Heading size="md" color="gray.800">
                      {sub?.package_name || "N/A"}
                    </Heading>

                    <Badge
                      colorPalette={isExpired ? "red" : "green"}
                      variant="subtle"
                    >
                      {isExpired ? "Expired" : "Active"}
                    </Badge>
                  </HStack>

                  <Text fontSize="xs" color="gray.500">
                    {currentCycle === MONTHLY ? "Monthly" : "Yearly"} billing
                  </Text>
                </Box>
              </HStack>

              <Separator
                orientation="vertical"
                height="40px"
                display={{ base: "none", md: "block" }}
              />

              <Box>
                <Text fontSize="xs" color="gray.500">
                  Member Limit
                </Text>
                <Text fontSize="lg" fontWeight="600" color="gray.800">
                  {allowedMembers.toLocaleString("en-IN")}
                </Text>
              </Box>

              <Separator
                orientation="vertical"
                height="40px"
                display={{ base: "none", md: "block" }}
              />

              <Box>
                <Text fontSize="xs" color="gray.500">
                  Active Members
                </Text>
                <Text fontSize="lg" fontWeight="600" color="gray.800">
                  {currentMembers.toLocaleString("en-IN")}
                </Text>
              </Box>

              <Separator
                orientation="vertical"
                height="40px"
                display={{ base: "none", md: "block" }}
              />

              <Box>
                <Text fontSize="xs" color="gray.500">
                  {isExpired ? "Expired On" : "Renewal Date"}
                </Text>

                <Text fontSize="lg" fontWeight="600" color="gray.800">
                  {sub?.end_date
                    ? new Date(sub.end_date).toLocaleDateString(
                        "en-GB",
                        {
                          day: "numeric",
                          month: "short",
                          year: "numeric",
                        }
                      )
                    : "N/A"}
                </Text>
              </Box>

              <Badge
                colorPalette="red"
                variant="subtle"
                px={3}
                py={1.5}
                borderRadius="md"
              >
                {Math.round(memberPct)}% Used
              </Badge>
            </Flex>
          </Box>

          <SimpleGrid
            columns={{ base: 1, lg: 3 }}
            gap={6}
            alignItems="start"
          >
            {/* LEFT COLUMN */}
            <Box gridColumn={{ lg: "span 2" }}>
              <HStack mb={4}>
                <Circle
                  size="36px"
                  bg="#fdf2f6"
                  color="#ae2050"
                >
                  <Icon as={LuPackage} boxSize={5} />
                </Circle>

                <Box>
                  <Heading size="md" color="#ae2050">
                    Available Upgrade Packages
                  </Heading>

                  <Text fontSize="sm" color="gray.500">
                    Select a package and billing cycle to compare prices.
                  </Text>
                </Box>
              </HStack>

              {/* BILLING CYCLE SELECTOR */}
              <Box
                bg="white"
                border="1px solid #e2e8f0"
                borderRadius="lg"
                p={4}
                mb={5}
              >
                <Text
                  fontSize="sm"
                  fontWeight="600"
                  color="gray.700"
                  mb={3}
                >
                  Choose Billing Cycle
                </Text>

                <HStack gap={3}>
                  <Button
                    flex="1"
                    variant={billingCycle === MONTHLY ? "solid" : "outline"}
                    bg={billingCycle === MONTHLY ? "#ae2050" : "white"}
                    color={billingCycle === MONTHLY ? "white" : "#ae2050"}
                    borderColor="#ae2050"
                    onClick={() => setBillingCycle(MONTHLY)}
                  >
                    Monthly
                  </Button>

                  <Button
                    flex="1"
                    variant={billingCycle === YEARLY ? "solid" : "outline"}
                    bg={billingCycle === YEARLY ? "#ae2050" : "white"}
                    color={billingCycle === YEARLY ? "white" : "#ae2050"}
                    borderColor="#ae2050"
                    onClick={() => setBillingCycle(YEARLY)}
                  >
                    Yearly
                  </Button>
                </HStack>

                <Text fontSize="xs" color="gray.500" mt={2}>
                  The selected billing cycle will be included in your
                  upgrade request.
                </Text>
              </Box>

              {/* PACKAGE CARDS */}
              {packages.length === 0 && (
                <Box
                  border="1px dashed #e2e8f0"
                  borderRadius="xl"
                  bg="white"
                  p={8}
                  textAlign="center"
                  mb={6}
                >
                  <Text fontSize="sm" color="gray.500">
                    No upgrade packages are available for your current plan.
                  </Text>
                </Box>
              )}

              <SimpleGrid
                columns={{ base: 1, md: 3 }}
                gap={4}
                mb={6}
              >
                {packages.map((pkg, idx) => {
                  const isSelected =
                    selectedPackage?.id === pkg.id;

                  const monthlyRate = getPackageRate(pkg, MONTHLY);
                  const yearlyRate = getPackageRate(pkg, YEARLY);

                  const displayedRate =
                    billingCycle === MONTHLY
                      ? monthlyRate
                      : yearlyRate;

                  return (
                    <Box
                      key={pkg.id}
                      onClick={() => setSelectedPackage(pkg)}
                      cursor="pointer"
                      position="relative"
                      border="2px solid"
                      borderColor={
                        isSelected ? "#ae2050" : "#e2e8f0"
                      }
                      bg={isSelected ? "#fffafb" : "white"}
                      borderRadius="xl"
                      p={5}
                      transition="all 0.2s"
                      _hover={{
                        borderColor: isSelected
                          ? "#ae2050"
                          : "gray.300",
                      }}
                    >
                      {idx === 0 && (
                        <Badge
                          position="absolute"
                          top="-10px"
                          left="50%"
                          transform="translateX(-50%)"
                          colorPalette="red"
                          variant="solid"
                          borderRadius="full"
                          px={3}
                        >
                          Recommended
                        </Badge>
                      )}

                      <VStack align="center" gap={2}>
                        <Heading
                          size="sm"
                          color={isSelected ? "#ae2050" : "gray.700"}
                        >
                          {pkg.name}
                        </Heading>

                        <Text
                          fontSize="sm"
                          fontWeight="700"
                          color="#ae2050"
                        >
                          {formatINR(displayedRate)}
                          <Text
                            as="span"
                            fontSize="xs"
                            color="gray.500"
                            fontWeight="normal"
                          >
                            {" "}
                            / member / month
                          </Text>
                        </Text>

                        <Text fontSize="xs" color="gray.500">
                          Monthly rate: {formatINR(monthlyRate)} / member
                        </Text>

                        <Text fontSize="xs" color="gray.500">
                          Yearly billing rate: {formatINR(yearlyRate)} / member / month
                        </Text>

                        <Text fontSize="xs" color="gray.500">
                          Member Limit: {pkg.member_limit}
                        </Text>
                      </VStack>

                      <Circle
                        size="20px"
                        border="2px solid"
                        borderColor={
                          isSelected ? "#ae2050" : "gray.300"
                        }
                        mt={4}
                        mx="auto"
                        display="flex"
                        alignItems="center"
                        justifyContent="center"
                      >
                        {isSelected && (
                          <Circle size="10px" bg="#ae2050" />
                        )}
                      </Circle>
                    </Box>
                  );
                })}
              </SimpleGrid>

              {/* SELECTED PACKAGE DETAILS */}
              {selectedPackage && (
                <Box
                  border="1px solid #e2e8f0"
                  borderRadius="xl"
                  bg="white"
                  p={6}
                >
                  <HStack mb={2}>
                    <Heading size="md" color="#ae2050">
                      {selectedPackage.name}
                    </Heading>

                    <Badge colorPalette="green" variant="subtle">
                      Available
                    </Badge>
                  </HStack>

                  <Text fontSize="sm" color="gray.500" mb={6}>
                    Review the package details and estimated list price.
                  </Text>

                  <SimpleGrid
                    columns={{ base: 2, md: 4 }}
                    gap={4}
                    mb={6}
                    bg="#fcfcfc"
                    p={4}
                    borderRadius="lg"
                  >
                    <Box>
                      <Text fontSize="xs" color="gray.500">
                        Billing Cycle
                      </Text>
                      <Text fontSize="sm" fontWeight="600">
                        {billingCycle === MONTHLY ? "Monthly" : "Yearly"}
                      </Text>
                    </Box>

                    <Box>
                      <Text fontSize="xs" color="gray.500">
                        Member Limit
                      </Text>
                      <Text fontSize="sm" fontWeight="600">
                        {selectedCapacity.toLocaleString("en-IN")} members
                      </Text>
                    </Box>

                    <Box>
                      <Text fontSize="xs" color="gray.500">
                        Rate Per Member / Month
                      </Text>
                      <Text fontSize="sm" fontWeight="600">
                        {formatINR(selectedRate)}
                      </Text>
                    </Box>

                    <Box>
                      <Text fontSize="xs" color="gray.500">
                        Billing Months
                      </Text>
                      <Text fontSize="sm" fontWeight="600">
                        {selectedBillingMonths}
                      </Text>
                    </Box>
                  </SimpleGrid>

                  <SimpleGrid columns={{ base: 1, md: 2 }} gap={6}>
                    <Box>
                      <Heading size="sm" color="#ae2050" mb={3}>
                        Package Features
                      </Heading>

                      <SimpleGrid columns={2} gap={2}>
                        {[
                          "All Sacramental Registers",
                          "Member Subscription Management",
                          "Advanced Accounting & Financial Reports",
                          "Email and SMS Notifications",
                          "Unlimited Users and Roles",
                          "Priority Technical Support",
                          "Automated Daily Backups",
                          "Data Export and API Access",
                        ].map((feat, i) => (
                          <HStack key={i} align="start" gap={2}>
                            <Icon
                              as={LuCircleCheck}
                              color="#ae2050"
                              boxSize={4}
                              mt={0.5}
                            />
                            <Text fontSize="xs" color="gray.600">
                              {feat}
                            </Text>
                          </HStack>
                        ))}
                      </SimpleGrid>
                    </Box>

                    <Box>
                      <Heading size="sm" color="#ae2050" mb={3}>
                        Estimated Package Pricing
                      </Heading>

                      <VStack align="stretch" gap={3} fontSize="sm">
                        <Flex justify="space-between">
                          <Text color="gray.600">
                            Rate Per Member / Month
                          </Text>
                          <Text fontWeight="500">
                            {formatINR(selectedRate)}
                          </Text>
                        </Flex>

                        <Flex justify="space-between">
                          <Text color="gray.600">
                            Package Capacity
                          </Text>
                          <Text fontWeight="500">
                            × {selectedCapacity.toLocaleString("en-IN")}
                          </Text>
                        </Flex>

                        <Flex justify="space-between">
                          <Text color="gray.600">
                            Billing Months
                          </Text>
                          <Text fontWeight="500">
                            × {selectedBillingMonths}
                          </Text>
                        </Flex>

                        <Separator />

                        <Flex justify="space-between">
                          <Text fontWeight="700" color="#ae2050">
                            Estimated Base Amount
                          </Text>
                          <Text fontWeight="700" color="#ae2050">
                            {formatINR(estimatedBaseAmount)}
                          </Text>
                        </Flex>

                        <Text fontSize="xs" color="gray.500">
                          Calculation: rate per member × package capacity ×
                          billing months. This is the package list-price
                          estimate, not the final upgrade bill. Any applicable
                          unused-time credit, prorated amount and tax will be
                          determined through the admin approval and billing
                          process.
                        </Text>
                      </VStack>
                    </Box>
                  </SimpleGrid>

                  <Separator my={6} />

                  {/* CURRENT VS TARGET COMPARISON */}
                  <Flex
                    justify="space-between"
                    align="center"
                    bg="#fffafb"
                    p={4}
                    borderRadius="lg"
                    border="1px solid #fdf2f6"
                    gap={3}
                  >
                    <Box>
                      <Text
                        fontSize="xs"
                        fontWeight="600"
                        color="#ae2050"
                      >
                        Current: {sub?.package_name || "Current Plan"}
                      </Text>

                      <Text fontSize="xs" color="gray.600">
                        {allowedMembers.toLocaleString("en-IN")} members
                      </Text>

                      <Text fontSize="xs" color="gray.600">
                        {currentCycle === MONTHLY ? "Monthly" : "Yearly"}:
                        {" "}
                        {formatINR(currentPeriodAmount)}
                      </Text>

                      <Text fontSize="xs" color="gray.500">
                        {currentBillingMonths} billing month(s)
                      </Text>
                    </Box>

                    <Icon
                      as={LuArrowRight}
                      color="#ae2050"
                      boxSize={5}
                      flexShrink={0}
                    />

                    <Box textAlign="right">
                      <Text
                        fontSize="xs"
                        fontWeight="600"
                        color="#ae2050"
                      >
                        Upgrade: {selectedPackage.name}
                      </Text>

                      <Text fontSize="xs" color="gray.600">
                        {selectedCapacity.toLocaleString("en-IN")} members
                      </Text>

                      <Text fontSize="xs" color="gray.600">
                        {billingCycle === MONTHLY ? "Monthly" : "Yearly"}:
                        {" "}
                        {formatINR(estimatedBaseAmount)}
                      </Text>

                      <Text fontSize="xs" color="gray.500">
                        {selectedBillingMonths} billing month(s)
                      </Text>
                    </Box>
                  </Flex>
                </Box>
              )}
            </Box>

            {/* RIGHT COLUMN: ENQUIRY FORM */}
            <Box
              border="1px solid #e2e8f0"
              borderRadius="xl"
              bg="white"
              p={6}
              boxShadow="sm"
              position={{ base: "static", lg: "sticky" }}
              top={6}
            >
              <HStack mb={2}>
                <Circle
                  size="32px"
                  bg="#fdf2f6"
                  color="#ae2050"
                >
                  <Icon as={LuCalendar} boxSize={4} />
                </Circle>

                <Box>
                  <Heading size="md" color="#ae2050">
                    Upgrade Request
                  </Heading>

                  <Text fontSize="xs" color="gray.500">
                    Submit your preferred package for admin review.
                  </Text>
                </Box>
              </HStack>

              <VStack gap={4} align="stretch" mt={6}>
                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Preferred Package
                  </Field.Label>
                  <Input
                    value={selectedPackage?.name || ""}
                    readOnly
                    bg="gray.50"
                  />
                </Field.Root>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Billing Cycle
                  </Field.Label>
                  <Input
                    value={
                      billingCycle === MONTHLY ? "Monthly" : "Yearly"
                    }
                    readOnly
                    bg="gray.50"
                  />
                </Field.Root>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Church Name
                  </Field.Label>
                  <Input
                    value={church?.name || ""}
                    readOnly
                    bg="gray.50"
                  />
                </Field.Root>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Contact Person *
                  </Field.Label>
                  <Input
                    value={form.contactPerson}
                    onChange={(e) =>
                      handleFieldChange("contactPerson", e.target.value)
                    }
                  />
                </Field.Root>

                <SimpleGrid columns={2} gap={3}>
                  <Field.Root>
                    <Field.Label fontSize="xs" fontWeight="600">
                      Mobile Number *
                    </Field.Label>
                    <Input
                      value={form.mobile}
                      onChange={(e) =>
                        handleFieldChange("mobile", e.target.value)
                      }
                    />
                  </Field.Root>

                  <Field.Root>
                    <Field.Label fontSize="xs" fontWeight="600">
                      Email *
                    </Field.Label>
                    <Input
                      type="email"
                      value={form.email}
                      onChange={(e) =>
                        handleFieldChange("email", e.target.value)
                      }
                    />
                  </Field.Root>
                </SimpleGrid>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Expected Members *
                  </Field.Label>
                  <Input
                    type="number"
                    min="1"
                    value={form.expectedMembers}
                    onChange={(e) =>
                      handleFieldChange("expectedMembers", e.target.value)
                    }
                  />
                </Field.Root>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Preferred Contact *
                  </Field.Label>

                  <select
                    className="chakra-select"
                    style={{
                      width: "100%",
                      padding: "8px",
                      borderRadius: "6px",
                      border: "1px solid #e2e8f0",
                    }}
                    value={form.preferredContact}
                    onChange={(e) =>
                      handleFieldChange("preferredContact", e.target.value)
                    }
                  >
                    <option>Phone Call</option>
                    <option>Email</option>
                    <option>WhatsApp</option>
                  </select>
                </Field.Root>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Preferred Date
                  </Field.Label>
                  <Input
                    type="date"
                    value={form.preferredDate}
                    onChange={(e) =>
                      handleFieldChange("preferredDate", e.target.value)
                    }
                  />
                </Field.Root>

                <Field.Root>
                  <Field.Label fontSize="xs" fontWeight="600">
                    Requirements / Message
                  </Field.Label>
                  <Textarea
                    placeholder="Tell us about your upgrade requirements..."
                    rows={3}
                    value={form.requirements}
                    onChange={(e) =>
                      handleFieldChange("requirements", e.target.value)
                    }
                  />
                </Field.Root>

                <Checkbox.Root
                  checked={form.agreed}
                  onCheckedChange={(e) =>
                    handleFieldChange("agreed", !!e.checked)
                  }
                  size="sm"
                >
                  <Checkbox.HiddenInput />
                  <Checkbox.Control>
                    <Checkbox.Indicator />
                  </Checkbox.Control>
                  <Checkbox.Label fontSize="xs" color="gray.600">
                    I agree to be contacted regarding this upgrade request.
                  </Checkbox.Label>
                </Checkbox.Root>

                <Button
                  bg="#ae2050"
                  color="white"
                  w="full"
                  mt={2}
                  size="lg"
                  onClick={handleSubmit}
                  loading={isSubmitting}
                  disabled={
                    isExpired ||
                    !selectedPackage ||
                    packages.length === 0
                  }
                  _hover={{ bg: "#7d1538" }}
                >
                  Submit Upgrade Request
                </Button>

                <Box
                  bg="#fffafb"
                  p={3}
                  borderRadius="md"
                  textAlign="center"
                  border="1px solid #fdf2f6"
                >
                  <Text fontSize="xs" color="#ae2050" fontStyle="italic">
                    Your request will be reviewed by the admin team.
                    Your package changes only after approval and verified
                    payment.
                  </Text>
                </Box>
              </VStack>
            </Box>
          </SimpleGrid>
        </Container>
      </Box>

      <Footer />
    </Box>
  );
};

export default UpgradePackagePage;
