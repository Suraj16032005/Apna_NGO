import React, { useState, useEffect } from "react";
import API from "../services/api";
import UploadSection from "../components/UploadSection";
import ProgressBar from "../components/ProgressBar";
import StatsCards from "../components/StatsCards";
import Filters from "../components/Filters";
import CaseCard from "../components/CaseCard";

const HIGH_COURTS = [
    "Bombay",
    "Delhi",
    "Madras",
    "Calcutta",
    "Allahabad",
    "Karnataka",
    "Kerala",
    "Gujarat",
    "Punjab & Haryana",
    "Rajasthan",
    "Patna",
    "Orissa",
    "Jharkhand",
    "Chhattisgarh",
    "Madhya Pradesh",
    "Jammu & Kashmir and Ladakh",
    "Himachal Pradesh",
    "Uttarakhand",
    "Sikkim",
    "Tripura",
    "Meghalaya",
    "Manipur",
    "Nagaland",
    "Telangana",
    "Andhra Pradesh"
];

export default function Dashboard() {
    const [courtFiles, setCourtFiles] = useState({});
    const [cases, setCases] = useState([]);
    const [loading, setLoading] = useState(false);

    const [searchTerm, setSearchTerm] = useState("");
    const [legalCategory, setLegalCategory] = useState("");
    const [filingType, setFilingType] = useState("");
    const [cityFilter, setCityFilter] = useState("");
    const [highCourtFilter, setHighCourtFilter] = useState("");
    
    const [progress, setProgress] = useState(0);
    const [progressStatus, setProgressStatus] = useState({
        text: "",
        completed: 0,
        total: 0
    });

    const [visibleCount, setVisibleCount] = useState(50);

    // Reset visible count when filter changes to prevent performance lag
    useEffect(() => {
        setVisibleCount(50);
    }, [searchTerm, legalCategory, filingType, cityFilter, highCourtFilter]);

    const activeCourts = Object.keys(courtFiles).filter(court => courtFiles[court]);

    const handleUpload = async () => {
        if (activeCourts.length === 0) return;

        const total = activeCourts.length;
        setLoading(true);
        setProgress(0);
        setCases([]); // Reset previous cases
        setVisibleCount(50);

        const allCases = [];

        for (let i = 0; i < total; i++) {
            const court = activeCourts[i];
            const file = courtFiles[court];

            setProgressStatus({
                text: `Initializing parser for ${court} High Court...`,
                completed: i,
                total: total
            });

            try {
                const formData = new FormData();
                formData.append("file", file);
                formData.append("court", court);

                const baseUrl = API.defaults.baseURL || "http://127.0.0.1:8000";
                const response = await fetch(`${baseUrl}/upload`, {
                    method: "POST",
                    body: formData,
                });

                if (!response.ok) {
                    throw new Error(`HTTP error! Status: ${response.status}`);
                }

                const reader = response.body.getReader();
                const decoder = new TextDecoder("utf-8");
                let buffer = "";

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;

                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split("\n");
                    buffer = lines.pop(); // Keep partial line in buffer

                    for (const line of lines) {
                        const trimmed = line.trim();
                        if (!trimmed || !trimmed.startsWith("data: ")) continue;

                        const dataStr = trimmed.slice(6);
                        try {
                            const data = JSON.parse(dataStr);
                            if (data.type === "case") {
                                allCases.push(data.case);
                            } else if (data.type === "progress") {
                                // Batch state updates to cases on progress events to avoid lag
                                setCases([...allCases]);
                                const currentProgress = ((i + (data.page / data.total_pages)) / total) * 100;
                                setProgress(Math.round(currentProgress));
                                setProgressStatus({
                                    text: `Parsing ${court} High Court... Page ${data.page}/${data.total_pages}`,
                                    completed: i,
                                    total: total
                                });
                            } else if (data.type === "error") {
                                console.error(`Server-side error parsing ${court}:`, data.detail);
                            }
                        } catch (err) {
                            console.error("Error decoding stream line:", err, trimmed);
                        }
                    }
                }

                // Final commit of cases for this file
                setCases([...allCases]);
                setProgress(Math.round(((i + 1) / total) * 100));

            } catch (error) {
                console.error(`Error parsing court ${court}:`, error);
                alert(`Failed to parse PDF for ${court} High Court. Proceeding with other courts.`);
                setProgress(Math.round(((i + 1) / total) * 100));
            }
        }

        setProgress(100);
        setProgressStatus({
            text: "All courts parsed successfully!",
            completed: total,
            total: total
        });
        setCases([...allCases]);

        setTimeout(() => {
            setLoading(false);
        }, 800);
    };

    // ----------------------------
    // Dynamic Cities
    // ----------------------------
    const cities = [
        ...new Set(cases.map(c => c.city || "Unknown"))
    ].sort();

    // ----------------------------
    // Filters
    // ----------------------------
    const filingTypes = [
        ...new Set(
            cases
                .map((c) => {
                    if (!c.case_no) return null;
                    return c.case_no.split("/")[0];
                })
                .filter(Boolean)
        ),
    ];

    const filteredCases = cases.filter((c) => {
        const matchesSearch =
            c.case_no?.toLowerCase().includes(searchTerm.toLowerCase()) ||
            c.petitioner?.toLowerCase().includes(searchTerm.toLowerCase()) ||
            c.respondent?.toLowerCase().includes(searchTerm.toLowerCase()) ||
            c.advocates?.join(" ").toLowerCase().includes(searchTerm.toLowerCase());

        let matchesLegalCategory = true;
        if (legalCategory === "State") {
            matchesLegalCategory = c.state_case === true;
        } else if (legalCategory) {
            matchesLegalCategory = c.case_type === legalCategory;
        }

        const casePrefix = c.case_no?.split("/")[0];
        const matchesFilingType = !filingType || casePrefix === filingType;
        const matchesCity = !cityFilter || c.city === cityFilter;
        const matchesHighCourt = !highCourtFilter || c.high_court === highCourtFilter;

        return (
            matchesSearch &&
            matchesLegalCategory &&
            matchesFilingType &&
            matchesCity &&
            matchesHighCourt
        );
    });

    // ----------------------------
    // KPIs
    // ----------------------------
    const totalCases = filteredCases.length;
    const criminalCases = filteredCases.filter((c) => c.case_type === "Criminal").length;
    const originalCases = filteredCases.filter((c) => c.case_type === "Original").length;
    const civilCases = filteredCases.filter((c) => c.case_type === "Civil").length;
    const stateCases = filteredCases.filter((c) => c.state_case === true).length;

    return (
        <div className="min-h-screen bg-slate-100">
            <div className="max-w-7xl mx-auto p-6">
                
                {/* HEADER */}
                <div className="mb-8">
                    <h1 className="text-4xl font-bold">
                        Sanjivani Legal Intelligence
                    </h1>
                    <p className="text-gray-500 mt-2">
                        Upload Cause List PDFs and analyze cases instantly
                    </p>
                </div>

                {/* UPLOAD SECTION */}
                <UploadSection
                    courtFiles={courtFiles}
                    setCourtFiles={setCourtFiles}
                    onParse={handleUpload}
                    loading={loading}
                    HIGH_COURTS={HIGH_COURTS}
                />

                {/* PROGRESS BAR */}
                <ProgressBar
                    loading={loading}
                    progress={progress}
                    progressStatus={progressStatus}
                />

                {/* KPI CARDS (Always Visible) */}
                <StatsCards
                    totalCases={totalCases}
                    criminalCases={criminalCases}
                    civilCases={civilCases}
                    originalCases={originalCases}
                    stateCases={stateCases}
                />

                {/* FILTERS & SEARCH (Always Visible) */}
                <Filters
                    legalCategory={legalCategory}
                    setLegalCategory={setLegalCategory}
                    filingType={filingType}
                    setFilingType={setFilingType}
                    filingTypes={filingTypes}
                    cityFilter={cityFilter}
                    setCityFilter={setCityFilter}
                    cities={cities}
                    highCourtFilter={highCourtFilter}
                    setHighCourtFilter={setHighCourtFilter}
                    HIGH_COURTS={HIGH_COURTS}
                    searchTerm={searchTerm}
                    setSearchTerm={setSearchTerm}
                />

                {/* CASE CARDS LIST */}
                <div className="space-y-6">
                    {filteredCases.slice(0, visibleCount).map((item, index) => (
                        <CaseCard
                            key={`${item.case_no}-${index}`}
                            item={item}
                            index={index}
                        />
                    ))}
                    {filteredCases.length > visibleCount && (
                        <div className="flex justify-center mt-6">
                            <button
                                onClick={() => setVisibleCount(prev => prev + 50)}
                                className="px-6 py-2.5 bg-slate-900 text-white font-bold rounded-lg hover:bg-slate-800 transition duration-150 shadow"
                            >
                                Load More Cases (Showing {visibleCount} of {filteredCases.length})
                            </button>
                        </div>
                    )}
                    {filteredCases.length === 0 && (
                        <div className="bg-white rounded-xl shadow p-8 text-center text-gray-500">
                            {cases.length === 0 
                                ? "No cause lists parsed yet. Please upload cause list PDFs next to the respective High Courts and parse them." 
                                : "No cases found matching the selected filters."
                            }
                        </div>
                    )}
                </div>

            </div>
        </div>
    );
}