/* Optional reading aid. Never edits model text or copy/export payloads. */
var LegalGlossary = (() => {
  const escape = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function matches(entries, text) {
    return entries.filter(e => e.aliases.some(a => new RegExp('\\b'+escape(a)+'\\b','i').test(text)));
  }
  function render(host, entries, text) {
    host.replaceChildren();
    const terms=matches(entries,text);
    host.hidden=!terms.length;
    if(!terms.length)return;
    const node=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n;};
    const panel=document.createElement('details');
    panel.append(node('summary','Understand legal terms ('+terms.length+')'));
    panel.append(node('p','Optional plain-language reading aid · experimental. Meanings explain terms; they do not change the summary or determine who wins.'));
    for(const term of terms){
      const item=document.createElement('details');
      item.append(node('summary',term.term),node('p',term.meaning));
      const link=node('a',term.source_label);
      if(term.source_url.startsWith('https://lawphil.net/')) {
        link.href=term.source_url;link.target='_blank';link.rel='noopener noreferrer';item.append(link);
      }
      panel.append(item);
    }
    host.append(panel);
  }
  return {matches,render};
})();
if(typeof module!=='undefined')module.exports=LegalGlossary;
