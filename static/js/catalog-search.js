(function () {
    "use strict";

    const forms = document.querySelectorAll(
        "[data-search-autocomplete]"
    );

    forms.forEach((form) => {
        const input = form.querySelector("[data-search-input]");
        const panel = form.querySelector("[data-search-suggestions]");
        const endpoint = form.dataset.suggestionsUrl;

        if (!input || !panel || !endpoint) {
            return;
        }

        let debounceTimer = null;
        let activeController = null;

        function closeSuggestions() {
            panel.hidden = true;
            panel.replaceChildren();
        }

        function showSuggestions(items) {
            panel.replaceChildren();

            if (!items.length) {
                closeSuggestions();
                return;
            }

            items.forEach((item) => {
                const link = document.createElement("a");
                link.className = "search-suggestion";
                link.href = item.url;

                const name = document.createElement("span");
                name.className = "search-suggestion-name";
                name.textContent = item.name;

                const price = document.createElement("span");
                price.className = "search-suggestion-price";
                price.textContent =
                    new Intl.NumberFormat("fa-IR").format(
                        item.price_rial
                    ) + " ریال";

                link.append(name, price);
                panel.appendChild(link);
            });

            panel.hidden = false;
        }

        async function fetchSuggestions(query) {
            if (activeController) {
                activeController.abort();
            }

            activeController = new AbortController();

            const url = new URL(endpoint, window.location.origin);
            url.searchParams.set("q", query);

            try {
                const response = await fetch(url, {
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    },
                    signal: activeController.signal
                });

                if (!response.ok) {
                    closeSuggestions();
                    return;
                }

                const data = await response.json();
                showSuggestions(data.results || []);
            } catch (error) {
                if (error.name !== "AbortError") {
                    closeSuggestions();
                }
            }
        }

        input.addEventListener("input", () => {
            const query = input.value.trim();

            clearTimeout(debounceTimer);

            if (query.length < 2) {
                if (activeController) {
                    activeController.abort();
                }

                closeSuggestions();
                return;
            }

            debounceTimer = setTimeout(() => {
                fetchSuggestions(query);
            }, 250);
        });

        input.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                closeSuggestions();
            }
        });

        document.addEventListener("click", (event) => {
            if (!form.contains(event.target)) {
                closeSuggestions();
            }
        });

        input.addEventListener("focus", () => {
            if (input.value.trim().length >= 2) {
                fetchSuggestions(input.value.trim());
            }
        });
    });
})();