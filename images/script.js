const year = document.querySelector("[data-current-year]");

if (year) {
    year.textContent = new Date().getFullYear();
}

const searchForm = document.getElementById("topic-search-form");
const searchInput = document.getElementById("topic-search");
const searchResults = document.getElementById("topic-search-results");

if (searchForm && searchInput && searchResults) {
    let activeRequest;

    searchInput.addEventListener("input", async () => {
        const query = searchInput.value.trim();
        searchResults.replaceChildren();
        if (activeRequest) {
            activeRequest.abort();
            activeRequest = undefined;
        }
        if (query.length < 2) {
            return;
        }

        activeRequest = new AbortController();
        const endpoint = new URL(searchForm.dataset.searchUrl, window.location.origin);
        endpoint.searchParams.set("q", query);

        try {
            const response = await fetch(endpoint, { signal: activeRequest.signal });
            if (!response.ok) {
                throw new Error("Search is temporarily unavailable.");
            }
            const data = await response.json();
            if (data.results.length === 0) {
                searchResults.textContent = "No matching lessons found.";
                return;
            }

            const list = document.createElement("ul");
            list.className = "search-result-list";
            data.results.forEach((result) => {
                const item = document.createElement("li");
                const link = document.createElement("a");
                link.className = "search-result-card";
                link.href = result.url;
                const title = document.createElement("strong");
                title.textContent = result.title;
                const summary = document.createElement("span");
                summary.textContent = result.summary;
                link.append(title, summary);
                item.append(link);
                list.append(item);
            });
            searchResults.append(list);
        } catch (error) {
            if (error.name !== "AbortError") {
                searchResults.textContent = error.message;
            }
        }
    });
}
