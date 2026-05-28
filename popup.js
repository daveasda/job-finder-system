const scanButton = document.getElementById("scan-github");
const scoreDisplay = document.getElementById("score-display");
const trendDisplay = document.getElementById("trend-display");
const errorDisplay = document.getElementById("error-display");

function setLoadingState(isLoading) {
  scanButton.disabled = isLoading;
  scanButton.textContent = isLoading ? "Analyzing..." : "Scan GitHub";
}

function isValidGithubProfileUrl(url) {
  try {
    const parsed = new URL(url);
    const pathParts = parsed.pathname.split("/").filter(Boolean);
    return (
      parsed.hostname.includes("github.com") &&
      pathParts.length >= 1 &&
      pathParts[0] !== "settings"
    );
  } catch (_) {
    return false;
  }
}

function renderTrend(trendRaw) {
  const trend = String(trendRaw || "").toUpperCase();
  trendDisplay.classList.remove("increasing", "decreasing");

  if (trend === "INCREASING") {
    trendDisplay.textContent = "↑ INCREASING";
    trendDisplay.classList.add("increasing");
    return;
  }

  if (trend === "DECREASING") {
    trendDisplay.textContent = "↓ DECREASING";
    trendDisplay.classList.add("decreasing");
    return;
  }

  trendDisplay.textContent = trend || "--";
}

scanButton.addEventListener("click", async () => {
  errorDisplay.textContent = "";
  setLoadingState(true);

  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const currentTabUrl = tabs?.[0]?.url;

    if (!currentTabUrl || !isValidGithubProfileUrl(currentTabUrl)) {
      throw new Error("Current tab is not a valid GitHub profile URL.");
    }

    const response = await fetch("http://localhost:8000/analyze/github", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ github_url: currentTabUrl }),
    });

    if (!response.ok) {
      let errorMessage = `Backend returned status ${response.status}`;
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch (_) {
        // Keep fallback message if body is not JSON.
      }
      throw new Error(errorMessage);
    }

    const data = await response.json();
    const trustScore = data.trust_score ?? data.score ?? "--";
    const trend = data.trend ?? "UNKNOWN";

    scoreDisplay.textContent =
      typeof trustScore === "number" ? `${trustScore}/100` : String(trustScore);
    renderTrend(trend);
  } catch (error) {
    scoreDisplay.textContent = "--";
    trendDisplay.textContent = "--";
    trendDisplay.classList.remove("increasing", "decreasing");
    errorDisplay.textContent = `Error: ${error.message}`;
  } finally {
    setLoadingState(false);
  }
});