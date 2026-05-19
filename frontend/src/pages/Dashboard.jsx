import React, { useState } from "react";
import axios from "axios";
import jsPDF from "jspdf";
import html2canvas from "html2canvas";

const Dashboard = () => {
  const [niche, setNiche] = useState("");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  // GENERATE STARTUP
  const generateStartup = async () => {
    if (!niche.trim()) {
      alert("Please enter startup niche");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setData(null);

      const response = await axios.post(
        "http://127.0.0.1:8000/startup-workflow",
        {
          niche,
        }
      );

      console.log("FULL RESPONSE:", response.data);

      const workflowData = response.data?.workflow;

      if (!workflowData) {
        setError("Invalid backend response.");
        return;
      }

      setData(workflowData);
    } catch (err) {
      console.error(err);

      if (err.response) {
        setError(
          err.response.data?.detail ||
            "Backend server error."
        );
      } else {
        setError("Backend connection failed.");
      }
    } finally {
      setLoading(false);
    }
  };

  // EXPORT PDF
  const exportPDF = async () => {
    const input = document.getElementById("report");

    if (!input) return;

    const canvas = await html2canvas(input, {
      scale: 2,
      useCORS: true,
    });

    const imgData = canvas.toDataURL("image/png");

    const pdf = new jsPDF("p", "mm", "a4");

    const pdfWidth = pdf.internal.pageSize.getWidth();

    const pageHeight =
      pdf.internal.pageSize.getHeight();

    const imgHeight =
      (canvas.height * pdfWidth) / canvas.width;

    let heightLeft = imgHeight;

    let position = 0;

    pdf.addImage(
      imgData,
      "PNG",
      0,
      position,
      pdfWidth,
      imgHeight
    );

    heightLeft -= pageHeight;

    while (heightLeft > 0) {
      position = heightLeft - imgHeight;

      pdf.addPage();

      pdf.addImage(
        imgData,
        "PNG",
        0,
        position,
        pdfWidth,
        imgHeight
      );

      heightLeft -= pageHeight;
    }

    pdf.save(
      `${
        data?.startup_idea?.startup_name || "startup"
      }_report.pdf`
    );
  };

  return (
    <div className="min-h-screen bg-black text-white overflow-hidden">
      {/* Background */}
      <div className="fixed inset-0 bg-gradient-to-br from-purple-900/20 via-black to-cyan-900/20"></div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 py-10">
        {/* HERO */}
        <div className="text-center mb-14">
          <h1 className="text-6xl font-extrabold bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 bg-clip-text text-transparent mb-4">
            🚀 ForgeMind X
          </h1>

          <p className="text-gray-400 text-xl">
            AI Startup Generator & Market Intelligence
            Platform
          </p>
        </div>

        {/* SEARCH */}
        <div className="bg-gray-900/60 backdrop-blur-xl border border-gray-800 rounded-3xl p-6 mb-10 shadow-2xl">
          <div className="flex flex-col md:flex-row gap-4">
            <input
              type="text"
              placeholder="Enter startup niche..."
              value={niche}
              onChange={(e) =>
                setNiche(e.target.value)
              }
              className="flex-1 bg-black/50 border border-gray-700 rounded-2xl px-5 py-4 outline-none focus:border-cyan-400 text-lg"
            />

            <button
              onClick={generateStartup}
              disabled={loading}
              className="bg-gradient-to-r from-cyan-500 to-blue-600 hover:scale-105 transition-all duration-300 px-8 py-4 rounded-2xl font-bold text-lg shadow-lg disabled:opacity-50"
            >
              {loading
                ? "Generating..."
                : "Generate"}
            </button>

            {data && (
              <button
                onClick={exportPDF}
                className="bg-gradient-to-r from-purple-600 to-pink-600 hover:scale-105 transition-all duration-300 px-8 py-4 rounded-2xl font-bold text-lg shadow-lg"
              >
                Export PDF
              </button>
            )}
          </div>

          {error && (
            <div className="mt-4 text-red-400 font-semibold">
              {error}
            </div>
          )}
        </div>

        {/* LOADING */}
        {loading && (
          <div className="flex flex-col items-center justify-center py-20">
            <div className="w-24 h-24 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin"></div>

            <p className="mt-6 text-xl text-cyan-400 animate-pulse">
              AI is building your startup...
            </p>
          </div>
        )}

        {/* RESULTS */}
        {data && (
          <div id="report">
            <div className="space-y-10">
              {/* Startup Hero */}
              <div className="bg-gradient-to-br from-cyan-900/40 to-purple-900/40 border border-cyan-500/30 rounded-3xl p-10 shadow-2xl">
                <div className="flex flex-col lg:flex-row justify-between gap-8">
                  <div>
                    <h2 className="text-5xl font-extrabold mb-4">
                      {
                        data.startup_idea
                          ?.startup_name
                      }
                    </h2>

                    <p className="text-cyan-400 text-2xl mb-6">
                      {
                        data.startup_idea
                          ?.tagline
                      }
                    </p>

                    <div className="space-y-5 text-gray-300">
                      <p>
                        <span className="text-red-400 font-bold">
                          Problem:
                        </span>{" "}
                        {
                          data.startup_idea
                            ?.problem
                        }
                      </p>

                      <p>
                        <span className="text-green-400 font-bold">
                          Solution:
                        </span>{" "}
                        {
                          data.startup_idea
                            ?.solution
                        }
                      </p>

                      <p>
                        <span className="text-yellow-400 font-bold">
                          Innovation:
                        </span>{" "}
                        {
                          data.startup_idea
                            ?.innovation
                        }
                      </p>

                      <p>
                        <span className="text-purple-400 font-bold">
                          Business Model:
                        </span>{" "}
                        {
                          data.startup_idea
                            ?.business_model
                        }
                      </p>
                    </div>
                  </div>

                  {/* Venture Score */}
                  <div className="flex items-center justify-center">
                    <div className="bg-black/40 border border-cyan-500 rounded-3xl p-8 text-center w-56">
                      <h3 className="text-gray-400 mb-2">
                        Venture Score
                      </h3>

                      <div className="text-7xl font-extrabold text-cyan-400">
                        {
                          data.startup_idea
                            ?.venture_score
                        }
                        /10
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* GRID */}
              <div className="grid lg:grid-cols-2 gap-8">
                {/* MVP Features */}
                <div className="bg-gray-900/70 border border-gray-800 rounded-3xl p-8">
                  <h2 className="text-3xl font-bold mb-6 text-cyan-400">
                    MVP Features
                  </h2>

                  <div className="space-y-4">
                    {data.startup_idea?.mvp_features?.map(
                      (feature, index) => (
                        <div
                          key={index}
                          className="bg-black/40 border border-gray-700 rounded-2xl p-4 hover:border-cyan-500 transition-all"
                        >
                          ✅ {feature}
                        </div>
                      )
                    )}
                  </div>
                </div>

                {/* Tech Stack */}
                <div className="bg-gray-900/70 border border-gray-800 rounded-3xl p-8">
                  <h2 className="text-3xl font-bold mb-6 text-purple-400">
                    Tech Stack
                  </h2>

                  <div className="flex flex-wrap gap-4">
                    {data.startup_idea?.tech_stack?.map(
                      (tech, index) => (
                        <span
                          key={index}
                          className="bg-gradient-to-r from-blue-600 to-purple-600 px-5 py-3 rounded-full font-semibold shadow-lg"
                        >
                          {tech}
                        </span>
                      )
                    )}
                  </div>
                </div>
              </div>

              {/* Pitch */}
              <div className="bg-gradient-to-r from-blue-900/50 to-purple-900/50 border border-purple-500/20 rounded-3xl p-8">
                <h2 className="text-3xl font-bold mb-6 text-pink-400">
                  Investor Pitch
                </h2>

                <pre className="whitespace-pre-wrap text-gray-200 leading-8 text-lg">
                  {data.pitch}
                </pre>
              </div>

              {/* Market Analysis */}
              <div className="bg-gray-900/70 border border-gray-800 rounded-3xl p-8">
                <h2 className="text-3xl font-bold mb-6 text-green-400">
                  Market Analysis
                </h2>

                {data.market_analysis
                  ?.analysis ? (
                  <div>
                    <p className="whitespace-pre-wrap text-gray-300 leading-8">
                      {
                        data.market_analysis
                          .analysis
                      }
                    </p>

                    {/* Sources */}
                    {data.market_analysis
                      ?.sources?.length >
                      0 && (
                      <div className="mt-8">
                        <h3 className="text-xl font-bold text-cyan-400 mb-4">
                          Sources
                        </h3>

                        <div className="space-y-3">
                          {data.market_analysis.sources.map(
                            (
                              source,
                              index
                            ) => (
                              <a
                                key={index}
                                href={
                                  source.url
                                }
                                target="_blank"
                                rel="noreferrer"
                                className="block bg-black/40 border border-gray-700 rounded-2xl p-4 hover:border-cyan-500 transition-all"
                              >
                                🔗{" "}
                                {source.title ||
                                  source.url}
                              </a>
                            )
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-gray-500">
                    No market analysis
                    generated.
                  </p>
                )}
              </div>

              {/* Competitor Analysis */}
              <div className="bg-gray-900/70 border border-gray-800 rounded-3xl p-8">
                <h2 className="text-3xl font-bold mb-6 text-red-400">
                  Competitor Analysis
                </h2>

                <pre className="whitespace-pre-wrap text-gray-300 leading-8">
                  {data.competitor_analysis}
                </pre>
              </div>

              {/* Product Plan */}
              <div className="bg-gray-900/70 border border-gray-800 rounded-3xl p-8">
                <h2 className="text-3xl font-bold mb-6 text-yellow-400">
                  Product Plan
                </h2>

                <pre className="whitespace-pre-wrap text-gray-300 leading-8">
                  {data.product_plan}
                </pre>
              </div>

              {/* Footer */}
              <div className="text-center py-10 text-gray-500">
                Built with AI • ForgeMind X •
                Next-Gen Startup Intelligence
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;