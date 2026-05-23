/**
 * content.js — Chat Files Extractor
 * Injected into AI chat pages.
 * Extracts all code blocks + their surrounding context (headings),
 * builds a markdown representation, then either:
 *  A) Sends it to the local server (localhost:5050) if running
 *  B) Downloads it as a .txt file for use with the CLI
 */

(function () {
  'use strict';

  // Avoid double injection
  if (window.__chatExtractorInjected) return;
  window.__chatExtractorInjected = true;

  // ── Detect site ──────────────────────────────────────────────────────
  const SITES = {
    'claude.ai':          extractClaude,
    'chatgpt.com':        extractChatGPT,
    'chat.openai.com':    extractChatGPT,
    'chat.deepseek.com':  extractDeepSeek,
    'gemini.google.com':  extractGemini,
    'aistudio.google.com':extractAIStudio,
  };
  const host = location.hostname;
  const extractor = Object.entries(SITES).find(([k]) => host.includes(k))?.[1];

  // ── Extraction functions ─────────────────────────────────────────────

  function getCodeBlocks(codeElems) {
    const result = [];
    codeElems.forEach(el => {
      // Try to find a language label
      const langEl = el.closest('[class*="language-"]') ||
                     el.querySelector('[class*="language-"]') ||
                     el.parentElement?.querySelector('.code-block-header, [data-lang]');
      const lang = (langEl?.dataset?.lang ||
                    [...(el.className?.split(' ')||[])].find(c=>c.startsWith('language-'))?.replace('language-','') ||
                    '');
      const code = el.innerText || el.textContent || '';
      // Context: look backward for nearest heading or paragraph
      let context = '';
      let node = el.closest('[class*="prose"], [class*="message"], article, section, div') || el;
      let prev = node.previousElementSibling;
      for (let i = 0; i < 5 && prev; i++, prev = prev?.previousElementSibling) {
        const tag = prev.tagName?.toLowerCase();
        if (['h1','h2','h3','h4','p','li'].includes(tag)) {
          context = prev.textContent?.trim() || '';
          break;
        }
      }
      result.push({ lang, code, context });
    });
    return result;
  }

  function buildMarkdown(blocks) {
    const lines = [];
    blocks.forEach(({ lang, code, context }, i) => {
      if (context) lines.push(`### ${context}\n`);
      lines.push('```' + lang);
      lines.push(code);
      lines.push('```\n');
    });
    return lines.join('\n');
  }

  function extractClaude() {
    const codeEls = document.querySelectorAll('pre code, .code-block code');
    return getCodeBlocks([...codeEls]);
  }

  function extractChatGPT() {
    const codeEls = document.querySelectorAll('pre code');
    return getCodeBlocks([...codeEls]);
  }

  function extractDeepSeek() {
    const codeEls = document.querySelectorAll('pre code, .md-code-block code');
    return getCodeBlocks([...codeEls]);
  }

  function extractGemini() {
    const codeEls = document.querySelectorAll('code-block code, pre code');
    return getCodeBlocks([...codeEls]);
  }

  function extractAIStudio() {
    const codeEls = document.querySelectorAll('pre code, ms-code-block code');
    return getCodeBlocks([...codeEls]);
  }

  // ── Message listener (from popup) ───────────────────────────────────
  chrome.runtime.onMessage.addListener((msg, sender, reply) => {
    if (msg.action === 'extract') {
      if (!extractor) {
        reply({ error: 'Site not supported: ' + host });
        return true;
      }
      try {
        const blocks = extractor();
        const markdown = buildMarkdown(blocks);
        reply({ blocks: blocks.length, markdown });
      } catch (e) {
        reply({ error: e.message });
      }
      return true;
    }
    if (msg.action === 'ping') {
      reply({ ok: true, site: host });
      return true;
    }
  });

})();
