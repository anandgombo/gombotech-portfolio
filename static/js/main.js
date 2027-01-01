(function () {
  "use strict";

  var root = document.documentElement;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var THEME_KEY = "gombotech-theme";
  var THEME_COLORS = { dark: "#090b0d", light: "#f5f6f0" };

  function prefersReducedMotion() {
    return reduceMotion.matches;
  }

  /* Theme toggle */
  var themeToggle = document.getElementById("theme-toggle");
  var themeColorMeta = document.getElementById("theme-color-meta");

  function applyTheme(theme) {
    root.dataset.theme = theme;
    if (themeToggle) {
      themeToggle.setAttribute("aria-label", theme === "dark" ? "Switch to light theme" : "Switch to dark theme");
    }
    if (themeColorMeta) {
      themeColorMeta.setAttribute("content", THEME_COLORS[theme] || THEME_COLORS.dark);
    }
  }

  applyTheme(root.dataset.theme === "light" ? "light" : "dark");

  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var next = root.dataset.theme === "light" ? "dark" : "light";
      applyTheme(next);
      try {
        localStorage.setItem(THEME_KEY, next);
      } catch (error) {
        /* Storage can be blocked; the theme still applies for this page view. */
      }
    });
  }

  /* Header state and scroll progress */
  var header = document.querySelector("[data-header]");
  var progressBar = document.getElementById("scroll-progress-bar");
  var ticking = false;

  function updateOnScroll() {
    ticking = false;
    var y = window.scrollY || window.pageYOffset;
    if (header) {
      header.classList.toggle("is-scrolled", y > 12);
    }
    if (progressBar) {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var ratio = max > 0 ? Math.min(Math.max(y / max, 0), 1) : 0;
      progressBar.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
    }
  }

  function requestScrollUpdate() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(updateOnScroll);
    }
  }

  window.addEventListener("scroll", requestScrollUpdate, { passive: true });
  window.addEventListener("resize", requestScrollUpdate);
  updateOnScroll();

  /* Mobile navigation */
  var menuToggle = document.getElementById("menu-toggle");
  var mobileMenu = document.getElementById("mobile-menu");

  function setMenu(open) {
    if (!menuToggle || !mobileMenu) {
      return;
    }
    menuToggle.setAttribute("aria-expanded", open ? "true" : "false");
    menuToggle.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
    mobileMenu.hidden = !open;
  }

  if (menuToggle && mobileMenu) {
    menuToggle.addEventListener("click", function () {
      setMenu(menuToggle.getAttribute("aria-expanded") !== "true");
    });
    mobileMenu.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        setMenu(false);
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && menuToggle.getAttribute("aria-expanded") === "true") {
        setMenu(false);
        menuToggle.focus();
      }
    });
    document.addEventListener("click", function (event) {
      if (menuToggle.getAttribute("aria-expanded") !== "true") {
        return;
      }
      if (!event.target.closest("#mobile-menu") && !event.target.closest("#menu-toggle")) {
        setMenu(false);
      }
    });
    window.addEventListener("resize", function () {
      if (window.innerWidth > 960) {
        setMenu(false);
      }
    });
  }

  /* Scroll reveal (opt-in from JS so content never hides without it) */
  var revealItems = Array.prototype.slice.call(document.querySelectorAll(".reveal")).filter(function (el) {
    return !el.closest(".hero");
  });

  if ("IntersectionObserver" in window && !prefersReducedMotion() && revealItems.length) {
    revealItems.forEach(function (el) {
      el.classList.add("will-reveal");
    });

    var revealObserver = new IntersectionObserver(
      function (entries, observer) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
    );

    revealItems.forEach(function (el) {
      revealObserver.observe(el);
    });

    // If the user turns reduced motion on mid-visit, show everything immediately.
    var onMotionChange = function () {
      if (prefersReducedMotion()) {
        revealItems.forEach(function (el) {
          el.classList.add("is-visible");
        });
        revealObserver.disconnect();
      }
    };
    if (reduceMotion.addEventListener) {
      reduceMotion.addEventListener("change", onMotionChange);
    }
  }

  /* Active navigation link */
  var navLinks = Array.prototype.slice.call(document.querySelectorAll(".site-nav a[href*='#']"));
  var sections = navLinks
    .map(function (link) {
      var id = link.hash;
      return id ? document.querySelector(id) : null;
    })
    .filter(Boolean);

  function setActive(id) {
    navLinks.forEach(function (link) {
      link.classList.toggle("is-active", link.hash === "#" + id);
    });
  }

  if ("IntersectionObserver" in window && sections.length) {
    var visible = {};
    var sectionObserver = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          visible[entry.target.id] = entry.isIntersecting;
        });
        for (var i = 0; i < sections.length; i += 1) {
          if (visible[sections[i].id]) {
            setActive(sections[i].id);
            return;
          }
        }
      },
      { rootMargin: "-45% 0px -50% 0px" }
    );
    sections.forEach(function (section) {
      sectionObserver.observe(section);
    });
  }

  /* Hero tilt */
  var tiltTarget = document.querySelector("[data-tilt]");
  if (tiltTarget && !prefersReducedMotion() && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    var stage = tiltTarget.querySelector(".hero-stage");
    if (stage) {
      tiltTarget.addEventListener("mousemove", function (event) {
        var rect = tiltTarget.getBoundingClientRect();
        var px = (event.clientX - rect.left) / rect.width - 0.5;
        var py = (event.clientY - rect.top) / rect.height - 0.5;
        stage.style.setProperty("--ry", (px * 7).toFixed(2) + "deg");
        stage.style.setProperty("--rx", (py * -6).toFixed(2) + "deg");
      });
      tiltTarget.addEventListener("mouseleave", function () {
        stage.style.setProperty("--ry", "0deg");
        stage.style.setProperty("--rx", "0deg");
      });
    }
  }
})();

/* Project detail dialog */
(function () {
  "use strict";

  var dialog = document.getElementById("project-dialog");
  if (!dialog || typeof dialog.showModal !== "function") {
    return;
  }
  var content = dialog.querySelector("[data-dialog-content]");
  var closeButton = dialog.querySelector("[data-dialog-close]");

  /* Free-hosted demo servers sleep; the portfolio's own API probes them so the dialog
     can say "starting up" instead of letting the visitor land on a gateway error page. */
  var WAKE_POLL_MS = 5000;
  var WAKE_MAX_TRIES = 36;
  var WAKE_TEXT = {
    checking: "Checking whether the live demo is awake\u2026",
    waking: "Free hosting: the demo server is starting up \u2014 usually 1\u20132 minutes. This note turns green when it answers, then open the live site.",
    ready: "Demo server is awake \u2014 the live site should open straight away.",
    down: "The demo server has not answered yet. It may still be starting \u2014 try again in a minute."
  };
  var wakeTimer = null;

  function stopWake() {
    if (wakeTimer) {
      window.clearTimeout(wakeTimer);
      wakeTimer = null;
    }
  }

  function startWake() {
    stopWake();
    var note = content.querySelector("[data-live-wake]");
    if (!note || typeof window.fetch !== "function") {
      return;
    }
    var slug = note.getAttribute("data-live-wake");
    var tries = 0;

    function show(state) {
      note.classList.remove("is-checking", "is-waking", "is-ready", "is-down");
      if (state === "unknown") {
        note.hidden = true;
        return;
      }
      note.hidden = false;
      note.textContent = WAKE_TEXT[state] || WAKE_TEXT.down;
      note.classList.add("is-" + state);
    }

    function poll() {
      tries += 1;
      function retry() {
        if (tries < WAKE_MAX_TRIES) {
          wakeTimer = window.setTimeout(poll, WAKE_POLL_MS);
        }
      }
      window.fetch("/api/v1/projects/" + encodeURIComponent(slug) + "/status/", {
        headers: { Accept: "application/json" }
      })
        .then(function (response) {
          return response.ok ? response.json() : { state: "down" };
        })
        .then(function (data) {
          if (note !== content.querySelector("[data-live-wake]")) {
            return;
          }
          var state = data && data.state ? data.state : "down";
          show(state);
          if (state !== "ready") {
            retry();
          }
        })
        .catch(function () {
          if (note !== content.querySelector("[data-live-wake]")) {
            return;
          }
          show("down");
          retry();
        });
    }

    show("checking");
    poll();
  }

  function openProject(slug, trigger) {
    var template = document.getElementById("project-detail-" + slug);
    if (!template || !content) {
      return;
    }
    content.replaceChildren(template.content.cloneNode(true));
    dialog.dataset.trigger = trigger ? trigger.getAttribute("data-project-open") : "";
    dialog.showModal();
    if (closeButton) {
      closeButton.focus();
    }
    startWake();
  }

  function closeProject() {
    if (dialog.open) {
      dialog.close();
    }
  }

  document.addEventListener("click", function (event) {
    var opener = event.target.closest("[data-project-open]");
    if (opener) {
      event.preventDefault();
      openProject(opener.getAttribute("data-project-open"), opener);
    }
  });

  if (closeButton) {
    closeButton.addEventListener("click", closeProject);
  }

  // A click on the backdrop lands on the dialog element itself.
  dialog.addEventListener("click", function (event) {
    if (event.target === dialog) {
      closeProject();
    }
  });

  dialog.addEventListener("close", function () {
    stopWake();
    var slug = dialog.dataset.trigger;
    if (content) {
      content.replaceChildren();
    }
    dialog.dataset.trigger = "";
    if (slug) {
      var trigger = document.querySelector('[data-project-open="' + slug + '"]');
      if (trigger) {
        trigger.focus();
      }
    }
  });
})();

/* Contact form */
(function () {
  "use strict";

  var form = document.querySelector("[data-contact-form]");
  if (!form) {
    return;
  }
  var submitButton = document.getElementById("contact-submit");
  var statusBox = document.getElementById("form-status");
  var label = submitButton ? submitButton.querySelector(".button-label") : null;
  var messageField = document.getElementById("id_message");
  var messageCount = document.getElementById("message-count");
  var tokenField = document.getElementById("id_form_token");
  var FIELD_ORDER = ["name", "email", "subject", "message"];
  var sending = false;

  function updateCount() {
    if (messageField && messageCount) {
      messageCount.textContent = String(messageField.value.length);
    }
  }

  if (messageField) {
    messageField.addEventListener("input", updateCount);
    updateCount();
  }

  function clearErrors() {
    form.querySelectorAll(".field-error[data-client-error]").forEach(function (node) {
      node.remove();
    });
    FIELD_ORDER.forEach(function (name) {
      var field = form.elements[name];
      if (field) {
        field.removeAttribute("aria-invalid");
      }
    });
  }

  function setStatus(kind, lines) {
    if (!statusBox) {
      return;
    }
    statusBox.replaceChildren();
    statusBox.classList.toggle("form-status--success", kind === "success");
    statusBox.classList.toggle("form-status--error", kind === "error");
    lines.forEach(function (line) {
      var p = document.createElement("p");
      p.textContent = line;
      statusBox.appendChild(p);
    });
    statusBox.hidden = false;
    statusBox.setAttribute("role", kind === "error" ? "alert" : "status");
  }

  function clearStatus() {
    if (statusBox) {
      statusBox.hidden = true;
      statusBox.replaceChildren();
    }
  }

  function showFieldErrors(errors) {
    var firstField = null;
    Object.keys(errors).forEach(function (name) {
      var messages = errors[name] || [];
      if (name === "__all__") {
        return;
      }
      var field = form.elements[name];
      if (!field || !messages.length) {
        return;
      }
      field.setAttribute("aria-invalid", "true");
      if (!firstField) {
        firstField = field;
      }
      var errorId = field.id + "-client-error";
      var note = form.querySelector("#" + errorId);
      if (!note) {
        note = document.createElement("p");
        note.className = "field-error";
        note.id = errorId;
        note.setAttribute("data-client-error", "");
        var wrapper = field.closest(".form-field");
        if (wrapper) {
          wrapper.appendChild(note);
        }
      }
      note.textContent = messages[0];
      var describedBy = (field.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean);
      if (describedBy.indexOf(errorId) === -1) {
        describedBy.push(errorId);
        field.setAttribute("aria-describedby", describedBy.join(" "));
      }
    });
    return firstField;
  }

  function setLoading(loading) {
    sending = loading;
    if (!submitButton) {
      return;
    }
    submitButton.disabled = loading;
    submitButton.classList.toggle("is-loading", loading);
    submitButton.setAttribute("aria-busy", loading ? "true" : "false");
    if (label) {
      label.textContent = loading ? "Sending..." : "Send message";
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (sending) {
      return;
    }
    clearErrors();
    clearStatus();

    if (typeof form.checkValidity === "function" && !form.checkValidity()) {
      form.reportValidity();
      return;
    }

    var body = new FormData(form);
    setLoading(true);

    fetch(form.action, {
      method: "POST",
      body: body,
      credentials: "same-origin",
      headers: {
        "X-Requested-With": "XMLHttpRequest",
        Accept: "application/json",
      },
    })
      .then(function (response) {
        return response
          .json()
          .catch(function () {
            return { ok: false, message: "Something went wrong while sending. Please try again." };
          })
          .then(function (data) {
            return { status: response.status, data: data };
          });
      })
      .then(function (result) {
        var data = result.data || {};
        if (data.ok) {
          form.reset();
          clearErrors();
          updateCount();
          if (tokenField && data.form_token) {
            tokenField.value = data.form_token;
          }
          setStatus("success", [
            data.message || "Thanks - your message has been received.",
            "I'll reply to the email address you shared.",
          ]);
          if (statusBox) {
            statusBox.focus({ preventScroll: false });
          }
          return;
        }
        var lines = [];
        if (data.errors) {
          Object.keys(data.errors).forEach(function (name) {
            (data.errors[name] || []).forEach(function (message) {
              lines.push(message);
            });
          });
          var firstInvalid = showFieldErrors(data.errors);
          if (firstInvalid) {
            firstInvalid.focus();
          }
        }
        if (!lines.length) {
          lines.push(data.message || "Something went wrong while sending. Please try again.");
        }
        setStatus("error", lines);
      })
      .catch(function () {
        setStatus("error", ["Could not reach the server. Check your connection and try again."]);
      })
      .then(function () {
        setLoading(false);
      });
  });
})();

/* Project filters: status + technology chips refine the grid; hidden without JS */
(function () {
  "use strict";

  var bar = document.querySelector("[data-project-filters]");
  if (!bar) {
    return;
  }
  var cards = Array.prototype.slice.call(document.querySelectorAll("[data-project-card]"));
  if (cards.length < 2) {
    return;
  }

  var statusChips = Array.prototype.slice.call(bar.querySelectorAll("[data-filter-status]"));
  var techChips = Array.prototype.slice.call(bar.querySelectorAll("[data-filter-tech]"));
  var countEl = bar.querySelector("[data-filter-count]");
  var clearBtn = bar.querySelector("[data-filter-clear]");
  var state = { status: "all", tech: "all" };

  function setActive(chips, attr, value) {
    chips.forEach(function (chip) {
      var active = chip.getAttribute(attr) === value;
      chip.classList.toggle("is-active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function cardMatches(card) {
    if (state.status !== "all" && card.getAttribute("data-project-status") !== state.status) {
      return false;
    }
    if (state.tech !== "all") {
      var techs = (card.getAttribute("data-project-tech") || "").split("|");
      if (techs.indexOf(state.tech) === -1) {
        return false;
      }
    }
    return true;
  }

  function apply() {
    var shown = 0;
    cards.forEach(function (card) {
      var match = cardMatches(card);
      card.hidden = !match;
      if (match) {
        card.classList.remove("will-reveal");
        shown += 1;
      }
    });
    var filtered = state.status !== "all" || state.tech !== "all";
    if (countEl) {
      countEl.textContent = shown === 0
        ? "No projects match these filters."
        : "Showing " + shown + " of " + cards.length + (filtered ? " matching projects." : " projects.");
    }
    if (clearBtn) {
      clearBtn.hidden = !filtered;
    }
  }

  statusChips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      state.status = chip.getAttribute("data-filter-status");
      setActive(statusChips, "data-filter-status", state.status);
      apply();
    });
  });

  techChips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      state.tech = chip.getAttribute("data-filter-tech");
      setActive(techChips, "data-filter-tech", state.tech);
      apply();
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      state.status = "all";
      state.tech = "all";
      setActive(statusChips, "data-filter-status", "all");
      setActive(techChips, "data-filter-tech", "all");
      apply();
      var firstChip = statusChips[0] || techChips[0];
      if (firstChip) {
        firstChip.focus();
      }
    });
  }

  bar.hidden = false;
  apply();
})();

/* Free-hosted demos sleep when idle: a "Live" click opens the portfolio's small waiting
   page, which redirects to the app once its server answers, instead of a gateway error. */
(function () {
  "use strict";

  document.addEventListener("click", function (event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    var link = event.target.closest ? event.target.closest("a[data-live-go]") : null;
    if (!link) {
      return;
    }
    event.preventDefault();
    window.open(link.getAttribute("data-live-go"), "_blank", "noopener");
  });
})();

/* GitHub dashboard: language chips filter the live repository cards */
(function () {
  "use strict";

  var chips = Array.prototype.slice.call(document.querySelectorAll("[data-gh-filter]"));
  var list = document.querySelector("[data-gh-list]");
  if (!chips.length || !list) {
    return;
  }
  var repos = Array.prototype.slice.call(list.querySelectorAll(".gh-repo"));
  var empty = document.querySelector("[data-gh-empty]");

  function apply(value) {
    var shown = 0;
    repos.forEach(function (repo) {
      var match = value === "all" || repo.getAttribute("data-lang") === value;
      repo.hidden = !match;
      if (match) {
        repo.classList.remove("will-reveal");
        shown += 1;
      }
    });
    if (empty) {
      empty.hidden = shown !== 0;
    }
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      chips.forEach(function (other) {
        var active = other === chip;
        other.classList.toggle("is-active", active);
        other.setAttribute("aria-pressed", active ? "true" : "false");
      });
      apply(chip.getAttribute("data-gh-filter"));
    });
  });
})();

