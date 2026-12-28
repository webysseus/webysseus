"use strict";

/**
 * Webysseus storefront interactions.
 *
 * The administrator chooses the default theme.
 * Customers can override it only when that option is enabled.
 */

document.addEventListener("DOMContentLoaded", function () {
    const root = document.documentElement;
    const themeButton = document.querySelector(".theme-toggle");
    const themeIcon = document.querySelector(".theme-icon");

    const allowOverride = root.dataset.themeOverride !== "false";

    function updateThemeButton(theme) {
        if (!themeButton || !themeIcon) {
            return;
        }

        const isDark = theme === "dark";

        themeIcon.textContent = isDark ? "☀" : "☾";

        themeButton.setAttribute(
            "aria-label",
            isDark ? "فعال کردن پوسته روشن" : "فعال کردن پوسته تاریک"
        );

        themeButton.setAttribute("aria-pressed", String(isDark));
    }

    function applyTheme(theme) {
        root.dataset.theme = theme;
        updateThemeButton(theme);

        if (allowOverride) {
            try {
                localStorage.setItem("webysseus-theme", theme);
            } catch (error) {
                // Theme still works for the current page.
            }
        }
    }

    const initialTheme = root.dataset.theme === "dark" ? "dark" : "light";

    updateThemeButton(initialTheme);

    if (!allowOverride || !themeButton || !themeIcon) {
        return;
    }

    themeButton.addEventListener("click", function () {
        const currentTheme = root.dataset.theme;
        const nextTheme = currentTheme === "dark" ? "light" : "dark";

        applyTheme(nextTheme);
    });
});