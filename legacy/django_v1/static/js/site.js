/* NCRDeal.in — progressive enhancement for navigation, galleries and forms. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Theme ---------- */
  var themeButton = document.querySelector(".theme-toggle");
  var themeIcon = themeButton ? themeButton.querySelector(".material-symbols-outlined") : null;

  function applyTheme(theme) {
    var dark = theme === "dark";
    document.body.classList.toggle("dark-mode", dark);
    if (themeButton) {
      themeButton.setAttribute("aria-pressed", dark ? "true" : "false");
      themeButton.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
    }
    if (themeIcon) {
      themeIcon.textContent = dark ? "light_mode" : "dark_mode";
    }
  }

  var storedTheme = null;
  try {
    storedTheme = localStorage.getItem("ncrdeal-theme");
  } catch (error) {
    storedTheme = null;
  }
  applyTheme(storedTheme === "dark" ? "dark" : "light");

  if (themeButton) {
    themeButton.addEventListener("click", function () {
      var next = document.body.classList.contains("dark-mode") ? "light" : "dark";
      applyTheme(next);
      try {
        localStorage.setItem("ncrdeal-theme", next);
      } catch (error) {
        /* Storage may be unavailable; the theme still changes for this page. */
      }
    });
  }

  /* ---------- Navigation ---------- */
  var nav = document.getElementById("navbar");
  var navToggle = document.getElementById("nav-toggle");
  var navLinks = document.getElementById("nav-links");

  function closeMenu() {
    if (!navLinks || !navToggle) return;
    navLinks.classList.remove("open");
    navToggle.setAttribute("aria-expanded", "false");
    navToggle.setAttribute("aria-label", "Open navigation menu");
  }

  if (navToggle && navLinks) {
    navToggle.addEventListener("click", function () {
      var open = navLinks.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
      navToggle.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
    });
    navLinks.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", closeMenu);
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") closeMenu();
    });
  }

  function updateNavScroll() {
    if (!nav) return;
    nav.classList.toggle("scrolled", window.scrollY > 12);
  }
  updateNavScroll();
  window.addEventListener("scroll", updateNavScroll, { passive: true });

  /* ---------- Messages ---------- */
  document.querySelectorAll(".message-close").forEach(function (button) {
    button.addEventListener("click", function () {
      var message = button.closest(".site-message");
      if (message) message.remove();
    });
  });

  /* ---------- Fade-in ---------- */
  var fadeItems = Array.prototype.slice.call(document.querySelectorAll(".fade"));
  if (reduceMotion) {
    fadeItems.forEach(function (item) { item.classList.add("visible"); });
  } else if ("IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -60px 0px", threshold: 0.05 });
    fadeItems.forEach(function (item) { observer.observe(item); });
  } else {
    fadeItems.forEach(function (item) { item.classList.add("visible"); });
  }

  /* ---------- Mobile filters ---------- */
  var filterToggle = document.querySelector(".filter-toggle");
  var filterForm = document.getElementById("filter-form");
  if (filterToggle && filterForm) {
    filterToggle.addEventListener("click", function () {
      var open = filterForm.classList.toggle("open");
      filterToggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  /* ---------- Lightbox ---------- */
  var galleryButtons = Array.prototype.slice.call(document.querySelectorAll("[data-lightbox-src]"));
  var lightbox = document.getElementById("lightbox");
  if (galleryButtons.length && lightbox && typeof lightbox.showModal === "function") {
    var lightboxImage = document.getElementById("lightbox-image");
    var lightboxCaption = document.getElementById("lightbox-caption");
    var closeButton = lightbox.querySelector(".lightbox-close");
    var prevButton = lightbox.querySelector(".lightbox-prev");
    var nextButton = lightbox.querySelector(".lightbox-next");
    var currentIndex = 0;

    function showImage(index) {
      currentIndex = (index + galleryButtons.length) % galleryButtons.length;
      var button = galleryButtons[currentIndex];
      lightboxImage.src = button.getAttribute("data-lightbox-src");
      lightboxImage.alt = button.getAttribute("data-lightbox-alt") || "Property photograph";
      if (lightboxCaption) {
        lightboxCaption.textContent = (currentIndex + 1) + " of " + galleryButtons.length;
      }
    }

    galleryButtons.forEach(function (button, index) {
      button.addEventListener("click", function () {
        showImage(index);
        lightbox.showModal();
      });
    });

    if (closeButton) closeButton.addEventListener("click", function () { lightbox.close(); });
    if (prevButton) prevButton.addEventListener("click", function () { showImage(currentIndex - 1); });
    if (nextButton) nextButton.addEventListener("click", function () { showImage(currentIndex + 1); });
    lightbox.addEventListener("click", function (event) {
      if (event.target === lightbox) lightbox.close();
    });
    lightbox.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft") showImage(currentIndex - 1);
      if (event.key === "ArrowRight") showImage(currentIndex + 1);
    });
  }

  /* ---------- Share ---------- */
  document.querySelectorAll("[data-share-url]").forEach(function (button) {
    button.addEventListener("click", function () {
      var url = button.getAttribute("data-share-url");
      var title = button.getAttribute("data-share-title") || document.title;
      var original = button.innerHTML;
      function done(message) {
        button.textContent = message;
        window.setTimeout(function () { button.innerHTML = original; }, 2400);
      }
      if (navigator.share) {
        navigator.share({ title: title, url: url }).catch(function () {});
      } else if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(function () {
          done("Link copied");
        }).catch(function () {
          done("Copy failed");
        });
      } else {
        window.prompt("Copy this property link", url);
      }
    });
  });

  /* ---------- Click measurement ---------- */
  document.querySelectorAll("[data-track-channel]").forEach(function (link) {
    link.addEventListener("click", function () {
      var channel = link.getAttribute("data-track-channel");
      var property = link.getAttribute("data-track-property") || "";
      var params = new URLSearchParams({ channel: channel, page: window.location.pathname });
      if (property) params.set("property", property);
      try {
        fetch("/track/click/?" + params.toString(), {
          method: "GET",
          keepalive: true,
          credentials: "same-origin"
        });
      } catch (error) {
        /* Tracking must never block the contact action. */
      }
    });
  });

  /* ---------- Form double-submit guard ---------- */
  document.querySelectorAll("form[data-submit-once]").forEach(function (form) {
    form.addEventListener("submit", function () {
      if (!form.checkValidity()) return;
      var button = form.querySelector("button[type='submit']");
      if (!button) return;
      window.setTimeout(function () {
        button.disabled = true;
        button.textContent = "Sending…";
      }, 0);
    });
  });
})();
