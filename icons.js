/* Gleamvault — drawings (SVG) used by js/*.js. Loaded before js/*.js (index.html).
   Long drawings are cut between two tags and joined with + : the text is exactly the same. */
// language flags (language picker, card badges, card sheet)
const FLAGS = {
  fr:'<svg viewBox="0 0 3 2" preserveAspectRatio="xMidYMid slice"><rect width="1" height="2" fill="#002395"/><rect x="1" width="1" height="2" fill="#fff"/>'+
    '<rect x="2" width="1" height="2" fill="#ed2939"/></svg>',
  ja:'<svg viewBox="0 0 3 2" preserveAspectRatio="xMidYMid slice"><rect width="3" height="2" fill="#fff"/><circle cx="1.5" cy="1" r=".6" fill="#bc002d"/>'+
    '</svg>',
  en:'<svg viewBox="0 0 60 30" preserveAspectRatio="xMidYMid slice"><rect width="60" height="30" fill="#012169"/>'+
    '<path d="M0 0l60 30M60 0L0 30" stroke="#fff" stroke-width="6"/><path d="M0 0l60 30M60 0L0 30" stroke="#C8102E" stroke-width="2.4"/>'+
    '<path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/><path d="M30 0v30M0 15h60" stroke="#C8102E" stroke-width="6"/></svg>'
};
// show / hide the password
const EYE='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'+
    '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
const EYE_OFF='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'+
    '<path d="M2 12s3.6-7 10-7c2 0 3.8.7 5.2 1.6M22 12s-3.6 7-10 7c-2 0-3.8-.7-5.2-1.6"/><path d="M3 3l18 18"/></svg>';
// tab bar
const TAB_ICONS={
  collection:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round">'+
    '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/>'+
    '<rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/></svg>',
  add:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/>'+
    '<path d="M12 8v8M8 12h8"/></svg>',
  wishlist:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round">'+
    '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>',
  evolution:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19h16"/>'+
    '<path d="M5 15l4-4 3 3 6-7"/><path d="M15 7h3v3"/></svg>',
  data:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+
    '<circle cx="12" cy="12" r="3"/>'+
    '<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>'+
    '</svg>'
};
// Settings rows (inside <svg viewBox="0 0 24 24">, see viewData)
const SICON={
  lang:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9M12 3C9.5 5.6 8.2 8.6 8.2 12s1.3 6.4 3.8 9"/>',
  theme:'<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 0 0 18z" fill="currentColor"/>',
  pill:'<circle cx="12" cy="12" r="8"/><path d="M10 9.5c.6-1 3.5-1.2 3.5.8 0 1.6-2.6 1.4-2.6 1.4s2.9-.1 2.9 1.9c0 2-3.2 1.9-3.9.7"/>',
  safe:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
  scan:'<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><rect x="9" y="7.5" width="6" height="9" rx="1"/>',
  deal:'<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.5"/>',
  notif:'<path d="M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  exp:'<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>',
  imp:'<path d="M12 15V3"/><path d="M7 8l5-5 5 5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>',
  csv:'<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 10h16M4 15h16M10 4v16"/>',
  tour:'<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
  reload:'<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/>',
  manual:'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 12h6M12 9v6"/>',
  noimg:'<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-9 8M3 3l18 18"/>'
};
// cog of the « good deals » banner (Wishlist)
const GEAR='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+
    '<circle cx="12" cy="12" r="3"/>'+
    '<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>'+
    '</svg>';
// logo drawn on the shared wishlist picture
const SHARE_LOGO='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" aria-hidden="true"><rect width="512" height="512" rx="112" fill="#14213D"/>'+
    '<g transform="translate(251 266) scale(1.15) translate(-251 -266)"><g transform="rotate(-16 256 280)">'+
    '<rect x="166" y="140" width="180" height="252" rx="20" fill="#2B4170"/></g><g transform="rotate(-4 256 280)">'+
    '<rect x="166" y="140" width="180" height="252" rx="20" fill="#41639E"/></g><g transform="rotate(10 256 280)">'+
    '<rect x="166" y="140" width="180" height="252" rx="20" fill="#F6F2EA"/>'+
    '<rect x="180" y="154" width="152" height="224" rx="12" fill="none" stroke="#14213D" stroke-opacity="0.15" stroke-width="3"/><g class="star">'+
    '<g transform="translate(256 214)">'+
    '<polygon points="0,-30 7.64,-10.52 28.53,-9.27 12.36,4.02 17.63,24.27 0,13 -17.63,24.27 -12.36,4.02 -28.53,-9.27 -7.64,-10.52" fill="#F5A524" stroke="#F5A524" stroke-width="6" stroke-linejoin="round"/>'+
    '</g></g>'+
    '<polyline points="196,342 224,312 252,330 306,276" fill="none" stroke="#14213D" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>'+
    '<polyline points="280,276 306,276 306,302" fill="none" stroke="#14213D" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/></g></g>'+
    '<g class="sp1"><g transform="translate(408 118)">'+
    '<path d="M0,-34 C4,-10 10,-4 34,0 C10,4 4,10 0,34 C-4,10 -10,4 -34,0 C-10,-4 -4,-10 0,-34 Z" fill="#F5A524"/></g></g><g class="sp2">'+
    '<g transform="translate(446 170)"><path d="M0,-15 C2,-4 4,-2 15,0 C4,2 2,4 0,15 C-2,4 -4,2 -15,0 C-4,-2 -2,-4 0,-15 Z" fill="#F6F2EA"/></g></g>'+
    '<g class="dial"><g transform="translate(372 396)"><circle r="54" fill="#F5A524" stroke="#14213D" stroke-width="10"/><circle r="34" fill="#14213D"/>'+
    '<g stroke="#F5A524" stroke-width="7" stroke-linecap="round"><line x1="0" y1="0" x2="0" y2="-22"/><line x1="0" y1="0" x2="19" y2="11"/>'+
    '<line x1="0" y1="0" x2="-19" y2="11"/></g><circle r="8" fill="#F5A524"/><g fill="#14213D"><circle cx="0" cy="-44" r="3.5"/>'+
    '<circle cx="44" cy="0" r="3.5"/><circle cx="0" cy="44" r="3.5"/><circle cx="-44" cy="0" r="3.5"/></g></g></g></svg>';
// photo tips of the scan (screen after a failed scan, and once before the first scan): 4 small scenes, colours in styles.css (.stip)
const SCAN_CARD='<rect class="k" x="23" y="9" width="18" height="26" rx="2.5"/><rect class="a" x="25.5" y="12" width="13" height="9" rx="1"/>'+
    '<path class="l" d="M26 25h12M26 28.5h9M26 32h6"/>';
const SCAN_TIPS={
  light:'<svg viewBox="0 0 64 44" aria-hidden="true"><circle class="s" cx="11" cy="10" r="4.5"/>'+
    '<path class="r" d="M11 2v2.5M11 15.5V18M3 10h2.5M16.5 10H19M5.3 4.3l1.8 1.8M14.9 13.9l1.8 1.8M16.7 4.3l-1.8 1.8M7.1 13.9l-1.8 1.8"/>'+SCAN_CARD+'</svg>',
  flat:'<svg viewBox="0 0 64 44" aria-hidden="true"><path class="f" d="M17 9V4h5M42 4h5v5M47 35v5h-5M22 40h-5v-5"/>'+
    '<rect class="k" x="19" y="6" width="26" height="32" rx="3"/><rect class="a" x="22" y="9.5" width="20" height="12" rx="1"/>'+
    '<path class="l" d="M23 26h18M23 30h13M23 34h8"/></svg>',
  bg:'<svg viewBox="0 0 64 44" aria-hidden="true"><rect class="b" x="9" y="3" width="46" height="38" rx="4"/>'+SCAN_CARD+'</svg>',
  sleeve:'<svg viewBox="0 0 64 44" aria-hidden="true"><rect class="v" x="20.5" y="6.5" width="23" height="31" rx="3.5"/>'+SCAN_CARD+
    '<path class="g" d="M27 9h6L24 35v-8zM36 9h3L27 35h-3z"/></svg>'
};
// produits scellés : un pictogramme par type (pas d'image dans la source Cardmarket), tracés seuls (viewBox 0 0 24 24)
const SEALED_ICONS={
  display:'<rect x="3" y="7" width="18" height="13" rx="1.5"/><path d="M3 11h18M7 7V4h10v3M8 14.5h8"/>',
  etb:'<rect x="4" y="8" width="16" height="12" rx="1.5"/><path d="M3 5h18v3H3zM12 5v15M9 2.5l3 2.5 3-2.5"/>',
  coffret:'<path d="M4 9h16v11H4zM3 6h18v3H3z"/><path d="M12 6v14M12 6c-1.5-3-5-3-5-1s3 1 5 1c2 0 5 1 5-1s-3.5-2-5 1"/>',
  booster:'<path d="M7 3h10l-1 2 1 2v10l-1 2 1 2H7l1-2-1-2V7l1-2z"/><circle cx="12" cy="12" r="3"/>',
  tin:'<ellipse cx="12" cy="7" rx="8" ry="3"/><path d="M4 7v10c0 1.7 3.6 3 8 3s8-1.3 8-3V7"/><path d="M4 10c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  blister:'<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="5.5" r="1"/><rect x="7.5" y="9" width="9" height="9" rx="1.5"/>',
  deck:'<rect x="5" y="6" width="11" height="15" rx="1.5"/><path d="M8 3h10.5A1.5 1.5 0 0 1 20 4.5V18"/>',
  kit:'<rect x="3" y="7" width="18" height="13" rx="1.5"/><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 12h18M11 12v2h2v-2"/>'
};
