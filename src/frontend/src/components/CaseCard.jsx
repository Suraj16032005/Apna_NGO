import React from "react";

export default function CaseCard({ item, index }) {
    return (
        <div className="bg-white rounded-xl shadow p-6">
            <div className="flex justify-between items-start mb-4">
                <div>
                    <h2 className="text-xl font-bold">
                        {item.case_no}
                    </h2>
                    <p className="text-sm text-gray-500">
                        Page {item.page_no}
                    </p>
                </div>

                <div className="flex flex-col sm:flex-row gap-2 items-end sm:items-center">
                    {item.high_court && (
                        <span className="bg-slate-100 text-slate-700 border border-slate-200 px-3 py-1 rounded-full text-sm font-semibold flex items-center gap-1">
                            🏛 {item.high_court} High Court
                        </span>
                    )}
                    <span className="bg-blue-100 text-blue-700 px-3 py-1 rounded-full text-sm font-semibold">
                        {item.case_type}
                    </span>
                </div>
            </div>

            <p className="mb-2">
                <span className="font-semibold text-gray-700">
                    Petitioner:
                </span>{" "}
                {item.petitioner}
            </p>

            <p className="mb-2">
                <span className="font-semibold text-gray-700">
                    Respondent:
                </span>{" "}
                {item.respondent}
            </p>

            {item.linked_cases?.length > 0 && (
                <div className="mb-4 bg-gray-50 p-3 rounded-lg border border-gray-100">
                    <h3 className="font-semibold mb-2 text-sm text-gray-600">
                        Linked Cases
                    </h3>
                    <ul className="list-disc ml-6 text-sm text-gray-700">
                        {item.linked_cases.map((lc, idx) => (
                            <li key={idx}>
                                {lc.case_no}
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            <div className="mb-3 flex gap-2">
                <span className="bg-green-100 text-green-700 px-3 py-1 rounded-full text-sm">
                    {item.city}
                </span>
                {item.state_case && (
                    <span className="bg-indigo-100 text-indigo-700 px-3 py-1 rounded-full text-sm">
                        State Case
                    </span>
                )}
            </div>

            <p className="mb-4">
                <span className="font-semibold text-gray-700">
                    Advocates:
                </span>{" "}
                {item.advocates?.join(", ")}
            </p>

            {item.remarks_list?.length > 0 && (
                <div className="border-t border-gray-100 pt-3 mt-3">
                    <h3 className="font-semibold mb-3 text-sm text-gray-600">
                        Remarks
                    </h3>
                    <ol className="list-decimal ml-6 space-y-2 text-sm text-gray-700">
                        {item.remarks_list.map((remark, idx) => (
                            <li key={idx}>
                                {remark.replace(/^\d+[\)\]]\s*/, "")}
                            </li>
                        ))}
                    </ol>
                </div>
            )}
        </div>
    );
}
