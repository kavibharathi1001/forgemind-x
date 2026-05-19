import { useState } from "react";
import API from "../services/api";

export default function Home() {
  const [niche, setNiche] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const generateStartup = async () => {
    try {
      setLoading(true);

      const res = await API.post("/startup-workflow", {
        niche,
      });

      setResult(res.data.workflow.workflow);
    } catch (err) {
      console.error(err);
      alert("API Error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-black text-white p-10">
      <h1 className="text-5xl font-bold mb-3">
        ForgeMind-X
      </h1>

      <p className="text-gray-400 mb-10">
        AI Startup Generator Platform
      </p>

      <div className="flex gap-4">
        <input
          className="p-3 rounded bg-zinc-900 border border-zinc-700 w-full"
          placeholder="Enter startup niche..."
          value={niche}
          onChange={(e) => setNiche(e.target.value)}
        />

        <button
          onClick={generateStartup}
          className="bg-white text-black px-6 rounded font-semibold"
        >
          {loading ? "Generating..." : "Generate"}
        </button>
      </div>

      {result && (
        <div className="mt-10 bg-zinc-900 p-6 rounded-xl">
          <h2 className="text-3xl font-bold mb-4">
            {result.startup_idea.startup_name}
          </h2>

          <p className="text-gray-300 mb-5">
            {result.startup_idea.tagline}
          </p>

          <div className="space-y-4">
            <div>
              <h3 className="font-bold">Problem</h3>
              <p>{result.startup_idea.problem}</p>
            </div>

            <div>
              <h3 className="font-bold">Solution</h3>
              <p>{result.startup_idea.solution}</p>
            </div>

            <div>
              <h3 className="font-bold">Innovation</h3>
              <p>{result.startup_idea.innovation}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}