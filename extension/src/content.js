(function () {
  if (window.__communityshield_injected) return;
  window.__communityshield_injected = true;

  function analyzePage() {
    const { protocol, hostname } = window.location;
    const isHttps = protocol === "https:";
    const selectors = '[src^="http:"], [href^="http:"]';
    const mixedContent = isHttps && document.querySelector(selectors) !== null;

    const forms = Array.from(document.forms || []);
    const currentOrigin = window.location.origin;
    let crossOriginForms = 0;
    let httpForms = 0;
    let suspiciousInputs = 0;

    forms.forEach((form) => {
      const action = form.getAttribute("action") || "";
      if (action) {
        try {
          const actionUrl = new URL(action, window.location.href);
          if (actionUrl.origin !== currentOrigin) {
            crossOriginForms += 1;
          }
          if (actionUrl.protocol === "http:") {
            httpForms += 1;
          }
        } catch (error) {
          httpForms += 1;
        }
      }
      const inputs = form.querySelectorAll("input");
      inputs.forEach((input) => {
        const name = (input.getAttribute("name") || "").toLowerCase();
        if (name.includes("otp") || name.includes("token") || name.includes("pin")) {
          suspiciousInputs += 1;
        }
      });
    });

    const passwordInputs = document.querySelectorAll('input[type="password"]').length;

    const scriptTags = Array.from(document.scripts || []);
    let obfuscatedScripts = 0;
    scriptTags.forEach((script) => {
      const content = script.textContent || "";
      if (/eval\(/i.test(content) || /fromCharCode/i.test(content) || /atob\(/i.test(content)) {
        obfuscatedScripts += 1;
      }
      if (script.src && script.src.startsWith("http:")) {
        obfuscatedScripts += 1;
      }
    });

    const features = {
      mixed_content: mixedContent,
      cross_origin_forms: crossOriginForms,
      http_forms: httpForms,
      password_inputs: passwordInputs,
      obfuscated_scripts: obfuscatedScripts,
      fullscreen_requests: !!document.fullscreenElement,
      suspicious_inputs: suspiciousInputs,
    };

    function sendFeatures(retry = 0) {
      chrome.runtime.sendMessage(
        { type: "PAGE_FEATURES", url: window.location.href, features },
        () => {
          if (chrome.runtime.lastError && retry < 3) {
            setTimeout(() => sendFeatures(retry + 1), 500 * (retry + 1));
          }
        }
      );
    }

    sendFeatures();
  }

  analyzePage();
})();
