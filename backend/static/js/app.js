/**
 * FlavorVault — client-side interactivity (vanilla JS).
 *
 * Features:
 *   - Mobile hamburger menu toggle
 *   - Dynamic ingredient rows (add / remove)
 *   - Dynamic step rows (add / remove)
 *   - Star-rating selector
 *   - Confirm-delete dialogs
 *   - Flash-message dismiss
 */

document.addEventListener("DOMContentLoaded", function () {
  // -----------------------------------------------------------------------
  // Mobile menu toggle
  // -----------------------------------------------------------------------
  const menuButton = document.querySelector("#mobile-menu-button");
  const mobileMenu = document.querySelector("#mobile-menu");

  if (menuButton && mobileMenu) {
    menuButton.addEventListener("click", function () {
      mobileMenu.classList.toggle("hidden");
    });
  }

  // -----------------------------------------------------------------------
  // Dynamic ingredient rows
  // -----------------------------------------------------------------------
  const ingredientsContainer = document.querySelector("#ingredients-container");
  const addIngredientBtn = document.querySelector("#add-ingredient-btn");

  if (addIngredientBtn && ingredientsContainer) {
    addIngredientBtn.addEventListener("click", function () {
      const row = _createDynamicRow("ingredients", "e.g. 2 cups flour");
      ingredientsContainer.appendChild(row);
    });

    // Event delegation for remove buttons
    ingredientsContainer.addEventListener("click", function (e) {
      const removeBtn = e.target.closest(".remove-row-btn");
      if (!removeBtn) return;
      const rows = ingredientsContainer.querySelectorAll(".dynamic-row");
      if (rows.length > 1) {
        removeBtn.closest(".dynamic-row").remove();
      }
    });
  }

  // -----------------------------------------------------------------------
  // Dynamic step rows
  // -----------------------------------------------------------------------
  const stepsContainer = document.querySelector("#steps-container");
  const addStepBtn = document.querySelector("#add-step-btn");

  if (addStepBtn && stepsContainer) {
    addStepBtn.addEventListener("click", function () {
      const row = _createDynamicRow("steps", "Describe this step…");
      stepsContainer.appendChild(row);
    });

    stepsContainer.addEventListener("click", function (e) {
      const removeBtn = e.target.closest(".remove-row-btn");
      if (!removeBtn) return;
      const rows = stepsContainer.querySelectorAll(".dynamic-row");
      if (rows.length > 1) {
        removeBtn.closest(".dynamic-row").remove();
      }
    });
  }

  // -----------------------------------------------------------------------
  // Star-rating selector
  // -----------------------------------------------------------------------
  document.querySelectorAll(".star-rating").forEach(function (container) {
    const stars = container.querySelectorAll(".star");
    const hiddenInput = container.querySelector('input[type="hidden"]');

    stars.forEach(function (star) {
      star.addEventListener("click", function () {
        const value = parseInt(star.getAttribute("data-value"), 10);
        if (hiddenInput) {
          hiddenInput.value = value;
        }
        _updateStars(stars, value);
      });

      star.addEventListener("mouseenter", function () {
        const value = parseInt(star.getAttribute("data-value"), 10);
        _hoverStars(stars, value);
      });

      star.addEventListener("mouseleave", function () {
        const currentValue = hiddenInput ? parseInt(hiddenInput.value, 10) : 0;
        _resetStarsHover(stars, currentValue);
      });
    });
  });

  // -----------------------------------------------------------------------
  // Confirm-delete dialogs
  // -----------------------------------------------------------------------
  document.addEventListener("submit", function (e) {
    const form = e.target.closest("form[data-confirm]");
    if (!form) return;
    const message = form.getAttribute("data-confirm") || "Are you sure?";
    if (!confirm(message)) {
      e.preventDefault();
    }
  });

  // -----------------------------------------------------------------------
  // Flash-message dismiss
  // -----------------------------------------------------------------------
  document.addEventListener("click", function (e) {
    const dismissBtn = e.target.closest(".flash-dismiss");
    if (!dismissBtn) return;
    const alert = dismissBtn.closest(".flash-alert");
    if (alert) {
      alert.classList.add("flash-exit");
      alert.addEventListener("animationend", function () {
        alert.remove();
      });
    }
  });

  // -----------------------------------------------------------------------
  // Helpers
  // -----------------------------------------------------------------------

  /**
   * Create a dynamic input row for ingredients or steps.
   * @param {string} name  - The input name attribute (e.g. "ingredients").
   * @param {string} placeholder - Placeholder text.
   * @returns {HTMLDivElement}
   */
  function _createDynamicRow(name, placeholder) {
    var row = document.createElement("div");
    row.className = "dynamic-row flex items-center gap-2 mb-2";

    var input = document.createElement("input");
    input.type = "text";
    input.name = name;
    input.placeholder = placeholder;
    input.className =
      "flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:ring-primary-500";

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className =
      "remove-row-btn inline-flex items-center justify-center h-8 w-8 rounded-md text-gray-400 hover:text-red-500 hover:bg-red-50 transition-colors";
    btn.innerHTML =
      '<svg class="h-4 w-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/></svg>';
    btn.setAttribute("aria-label", "Remove");

    row.appendChild(input);
    row.appendChild(btn);
    return row;
  }

  /**
   * Mark stars as selected up to the given value.
   * @param {NodeList} stars
   * @param {number} value
   */
  function _updateStars(stars, value) {
    stars.forEach(function (s) {
      var v = parseInt(s.getAttribute("data-value"), 10);
      if (v <= value) {
        s.classList.add("selected");
      } else {
        s.classList.remove("selected");
      }
    });
  }

  /**
   * Apply hover highlight up to the given value.
   * @param {NodeList} stars
   * @param {number} value
   */
  function _hoverStars(stars, value) {
    stars.forEach(function (s) {
      var v = parseInt(s.getAttribute("data-value"), 10);
      if (v <= value) {
        s.classList.add("hovered");
      } else {
        s.classList.remove("hovered");
      }
    });
  }

  /**
   * Remove hover highlights and restore the selected state.
   * @param {NodeList} stars
   * @param {number} currentValue
   */
  function _resetStarsHover(stars, currentValue) {
    stars.forEach(function (s) {
      s.classList.remove("hovered");
    });
    _updateStars(stars, currentValue);
  }
});
