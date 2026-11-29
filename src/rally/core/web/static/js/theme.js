/* The light/dark switch. Presentation only (ADR-008 S-02).
 *
 * It stores one word, "dark" or "light", in localStorage. That is a per-viewer
 * convenience and not player data, so S-05 still holds: no token and nothing about
 * anybody's account goes anywhere JavaScript can read it.
 *
 * With nothing stored, the page follows the operating system through the media query
 * in the stylesheet. Choosing here overrides that until the viewer clears it.
 *
 * Every read and write is wrapped: localStorage throws in a private window, and a
 * theme switch is not worth breaking a page over.
 */
(function () {
  "use strict";

  var KEY = "rally-theme";

  function stored() {
    try {
      return localStorage.getItem(KEY);
    } catch (e) {
      return null;
    }
  }

  function remember(value) {
    try {
      localStorage.setItem(KEY, value);
    } catch (e) {
      /* A choice that cannot be saved still applies to this page. */
    }
  }

  function systemPrefersDark() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  function current() {
    return document.documentElement.getAttribute("data-theme") ||
      (systemPrefersDark() ? "dark" : "light");
  }

  function apply(theme) {
    document.documentElement.setAttribute("data-theme", theme);
  }

  function label(button, theme) {
    var goingTo = theme === "dark" ? "light" : "dark";
    button.textContent = theme === "dark" ? "Light" : "Dark";
    button.setAttribute("aria-label", "Switch to " + goingTo + " mode");
    button.setAttribute("title", "Switch to " + goingTo + " mode");
  }

  document.addEventListener("DOMContentLoaded", function () {
    var button = document.getElementById("theme-toggle");
    if (!button) {
      return;
    }
    label(button, current());
    button.hidden = false;

    button.addEventListener("click", function () {
      var next = current() === "dark" ? "light" : "dark";
      apply(next);
      remember(next);
      label(button, next);
    });
  });
})();
