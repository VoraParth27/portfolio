/* Portfolio interactions: theme, menu, scroll effects, animations, contact form. */
(function () {
  "use strict";

  var root = document.documentElement;
  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };

  /* ---- Preloader ------------------------------------------------------- */
  var preloader = $("#preloader");
  function hidePreloader() { if (preloader) preloader.classList.add("is-hidden"); }
  window.addEventListener("load", function () { setTimeout(hidePreloader, 250); });
  setTimeout(hidePreloader, 3000); // safety net if a slow font/CDN delays "load"

  /* ---- Theme toggle ---------------------------------------------------- */
  var themeBtn = $("#themeToggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
    });
  }

  /* ---- Mobile menu ----------------------------------------------------- */
  var menuBtn = $("#menuToggle");
  var navLinks = $("#navLinks");
  function setMenu(open) {
    if (!menuBtn || !navLinks) return;
    navLinks.classList.toggle("is-open", open);
    menuBtn.setAttribute("aria-expanded", String(open));
    menuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    menuBtn.querySelector("i").className = open ? "bi bi-x-lg" : "bi bi-list";
  }
  if (menuBtn) {
    menuBtn.addEventListener("click", function () { setMenu(!navLinks.classList.contains("is-open")); });
    $$("a", navLinks).forEach(function (a) { a.addEventListener("click", function () { setMenu(false); }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") setMenu(false); });
    document.addEventListener("click", function (e) {
      if (navLinks.classList.contains("is-open") && !navLinks.contains(e.target) && !menuBtn.contains(e.target)) setMenu(false);
    });
  }

  /* ---- Sticky navbar shadow + back-to-top ------------------------------ */
  var navbar = $("#navbar");
  var toTop = $("#backToTop");
  function onScroll() {
    var y = window.scrollY || window.pageYOffset;
    if (navbar) navbar.classList.toggle("is-scrolled", y > 10);
    if (toTop) toTop.classList.toggle("is-visible", y > 500);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  if (toTop) toTop.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  /* ---- Scroll reveal + skill bars -------------------------------------- */
  var reveals = $$(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        $$(".bar-fill", entry.target).forEach(function (bar) { bar.style.width = bar.dataset.level + "%"; });
        io.unobserve(entry.target);
      });
    }, { threshold: 0.12 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("is-visible"); });
    $$(".bar-fill").forEach(function (bar) { bar.style.width = bar.dataset.level + "%"; });
  }

  /* ---- Hero: rotating role text ("Full Stack Developer" <-> "AI/ML Enthusiast") */
  var typed = $("#roleTyped");
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (typed && !reduceMotion) {
    var roles = (typed.dataset.roles || "").split("|").filter(Boolean);
    if (roles.length) {
      root.classList.add("has-js"); // hides the static fallback text
      var r = 0, c = 0, deleting = false;
      (function tick() {
        var word = roles[r];
        c += deleting ? -1 : 1;
        typed.textContent = word.slice(0, c);
        var delay = deleting ? 45 : 85;
        if (!deleting && c === word.length) { delay = 1800; deleting = roles.length > 1; }
        else if (deleting && c === 0) { deleting = false; r = (r + 1) % roles.length; delay = 350; }
        setTimeout(tick, delay);
      })();
    }
  }

  /* ---- Skills: filter by category ---------------------------------------- */
  var filterBtns = $$(".filter-btn");
  if (filterBtns.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.dataset.filter;
        filterBtns.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-selected", String(on));
        });
        $$("#skillsGrid .skill-card").forEach(function (card) {
          var show = key === "all" || card.dataset.category === key;
          card.classList.toggle("is-hidden", !show);
          if (show) { // make sure revealed + bars filled
            card.classList.add("is-visible");
            $$(".bar-fill", card).forEach(function (bar) { bar.style.width = bar.dataset.level + "%"; });
          }
        });
      });
    });
  }

  /* ---- Highlight the current section in the menu ----------------------- */
  var sections = $$("main section[id]");
  var links = navLinks ? $$("a[data-section]", navLinks) : [];
  if ("IntersectionObserver" in window && sections.length && links.length) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        links.forEach(function (a) { a.classList.toggle("is-active", a.dataset.section === entry.target.id); });
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach(function (s) { spy.observe(s); });
  }

  /* ---- Smooth page transition for links to other pages ------------------ */
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    if (a.target === "_blank" || a.hasAttribute("download")) return;
    var url;
    try { url = new URL(a.href, location.href); } catch (err) { return; }
    var samePage = url.origin === location.origin && url.pathname === location.pathname;
    if (url.origin !== location.origin || samePage || url.pathname.indexOf("/resume/") === 0) return;
    e.preventDefault();
    document.body.classList.add("is-leaving");
    setTimeout(function () { location.href = a.href; }, 220);
  });
  // Restore the page if the user returns with the browser's back button.
  window.addEventListener("pageshow", function (e) { if (e.persisted) document.body.classList.remove("is-leaving"); });

  /* ---- Toasts ----------------------------------------------------------- */
  var stack = $("#toastStack");
  function toast(type, text) {
    if (!stack) return;
    var el = document.createElement("div");
    el.className = "toast toast-" + type;
    el.setAttribute("role", type === "error" ? "alert" : "status");
    var icon = document.createElement("i");
    icon.className = "bi " + (type === "success" ? "bi-check-circle-fill" : "bi-exclamation-triangle-fill");
    var span = document.createElement("span");
    span.textContent = text; // textContent: never inject HTML
    el.appendChild(icon); el.appendChild(span);
    stack.appendChild(el);
    requestAnimationFrame(function () { el.classList.add("is-visible"); });
    hideLater(el);
  }
  function hideLater(el) {
    setTimeout(function () {
      el.classList.remove("is-visible");
      setTimeout(function () { el.remove(); }, 500);
    }, 6000);
  }
  $$(".toast", stack).forEach(hideLater); // server-rendered (no-JS) messages

  /* ---- Contact form (AJAX with a normal-POST fallback) ------------------ */
  var form = $("#contactForm");
  if (form && window.fetch) {
    var submitBtn = $("#contactSubmit");

    function clearErrors() {
      $$(".field", form).forEach(function (f) { f.classList.remove("has-error"); });
      $$(".error", form).forEach(function (e) { e.textContent = ""; });
      var alertBox = $(".form-alert", form);
      if (alertBox) alertBox.remove();
    }

    function showErrors(errors) {
      Object.keys(errors || {}).forEach(function (name) {
        var holder = $('[data-error-for="' + name + '"]', form);
        if (holder) {
          holder.textContent = errors[name].join(" ");
          holder.closest(".field").classList.add("has-error");
        } else if (name === "__all__" || name === "ts") {
          var box = document.createElement("div");
          box.className = "form-alert"; box.setAttribute("role", "alert");
          box.textContent = errors[name].join(" ");
          form.insertBefore(box, form.firstChild.nextSibling);
        }
      });
    }

    // Quick checks in the browser (the server validates again - this is only for speed).
    function clientErrors() {
      var errs = {};
      var v = function (n) { return form.elements[n].value.trim(); };
      if (v("name").length < 2) errs.name = ["Please enter your name."];
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v("email"))) errs.email = ["Please enter a valid email address."];
      if (v("subject").length < 3) errs.subject = ["Please enter a subject (at least 3 characters)."];
      if (v("message").length < 10) errs.message = ["Your message is too short (at least 10 characters)."];
      return errs;
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      clearErrors();
      var errs = clientErrors();
      if (Object.keys(errs).length) {
        showErrors(errs);
        toast("error", "Please fix the highlighted fields.");
        return;
      }

      submitBtn.disabled = true;
      submitBtn.classList.add("is-loading");

      fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin"
      })
        .then(function (res) { return res.json().then(function (data) { return { res: res, data: data }; }); })
        .then(function (r) {
          if (r.data.ok) {
            toast("success", r.data.message);
            form.reset();
          } else {
            showErrors(r.data.errors);
            toast("error", r.data.message || "Something went wrong. Please try again.");
          }
        })
        .catch(function () { toast("error", "Network error. Please check your connection and try again."); })
        .then(function () {
          submitBtn.disabled = false;
          submitBtn.classList.remove("is-loading");
        });
    });
  }
})();
