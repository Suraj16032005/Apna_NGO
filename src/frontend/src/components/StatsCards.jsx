import React from "react";

export default function StatsCards({
    totalCases,
    criminalCases,
    civilCases,
    originalCases,
    stateCases
}) {
    const stats = [
        {
            title: "Total Cases",
            value: totalCases,
            color: "text-slate-900",
            bg: "bg-slate-50",
            border: "border-slate-200",
            icon: "⚖️"
        },
        {
            title: "Criminal Cases",
            value: criminalCases,
            color: "text-rose-600",
            bg: "bg-rose-50/50",
            border: "border-rose-100",
            icon: "🚨"
        },
        {
            title: "Civil Cases",
            value: civilCases,
            color: "text-blue-600",
            bg: "bg-blue-50/50",
            border: "border-blue-100",
            icon: "📜"
        },
        {
            title: "Original Cases",
            value: originalCases,
            color: "text-purple-600",
            bg: "bg-purple-50/50",
            border: "border-purple-100",
            icon: "🏛️"
        },
        {
            title: "State Cases",
            value: stateCases,
            color: "text-emerald-600",
            bg: "bg-emerald-50/50",
            border: "border-emerald-100",
            icon: "🇮🇳"
        }
    ];

    return (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
            {stats.map((stat) => (
                <div 
                    key={stat.title} 
                    className="bg-white p-4 rounded-xl shadow border border-slate-100 flex flex-col justify-between"
                >
                    <div className="flex justify-between items-center">
                        <h3 className="text-xs font-bold text-gray-500 uppercase tracking-wider">
                            {stat.title}
                        </h3>
                        <span className="text-lg">{stat.icon}</span>
                    </div>
                    <p className={`text-2xl font-black ${stat.color} mt-1`}>
                        {stat.value}
                    </p>
                </div>
            ))}
        </div>
    );
}
