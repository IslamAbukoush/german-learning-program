const app = document.querySelector('#app');
const sheet = document.querySelector('#sheet');
const deckOrder = ['Nouns','Verbs','Adjectives','Adverbs','Pronouns','Particles','Prepositions','Conjunctions','Articles','Determiners','Numerals','Interjections','Contractions'];
const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const paths = {back:'<path d="m15 4-8 8 8 8"/>',next:'<path d="m9 4 8 8-8 8"/>',audio:'<path d="m3 9 4 0 6-5v16l-6-5H3z"/><path d="M16 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>'};
const icon = name => `<svg aria-hidden="true" class="icon" viewBox="0 0 24 24">${paths[name]}</svg>`;
const back = name => `<button class="back" data-back>${icon('back')}${esc(name)}</button>`;
const mast = (left,right='') => `<header class="mast">${left}${right}</header>`;
const button = (id,label) => `<button type="button" class="primary" id="${id}">${esc(label)}</button>`;
const node = id => document.getElementById(id);
let course, words, deck, nounCategory = null, config, previous, session;
let screen = 'library', busy = false, player, playingControl;
let pronounGroupId = 'personal', activeVoice = 'Original', verbGroup = 'Present', pronounFocus = null;
const pilot = new URLSearchParams(location.search).has('pilot');
const historyKey = () => 'deutsch:v1:' + (pilot?'pilot:':'') + deck + (deck==='Nouns' && nounCategory ? ':'+nounCategory.id : '');

function duration(token) {
  return parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--'+token)) || 0;
}
async function fade(element,frames,ms) {
  if (!ms || !element) return;
  const animation = element.animate(frames,{duration:ms,easing:getComputedStyle(document.documentElement).getPropertyValue('--ease').trim(),fill:'both'});
  await animation.finished.catch(()=>{});
  animation.cancel();
}
function stopAudio() {
  if (player) { player.pause(); player = null; }
  playingControl?.setAttribute('aria-pressed','false');
  playingControl=null;
}
async function navigate(target,render) {
  if (busy) return;
  busy=true;
  stopAudio();
  try {
    const dark=target==='study'||target==='pronouns';
    const wasDark=screen==='study'||screen==='pronouns';
    const total = duration(dark!==wasDark?'screen':'reveal');
    await fade(app,[{opacity:1},{opacity:0}],total*.28);
    app.style.opacity='0';
    screen=target;
    document.body.classList.toggle('studying',dark);
    document.querySelector('meta[name=theme-color]').content=dark?'#151515':'#fafafa';
    render();
    window.scrollTo(0,0);
    const heading=app.querySelector('h1');
    if (heading) { heading.tabIndex=-1; heading.focus({preventScroll:true}); }
    await fade(app,[{opacity:0},{opacity:1}],total*.72);
    app.style.opacity='';
  } finally {busy=false;}
}
function library() {
  const rows=deckOrder.filter(d=>d==='Pronouns'||words.some(w=>w.deck===d)).map(d=>
    `<li><button class="deck-row" data-deck="${d}"><span>${d}</span>${icon('next')}</button></li>`).join('');
  app.innerHTML=mast('<span class="brand">Deutsch</span>')+`<div class="spread">
    <section class="intro"><h1>Library</h1><p class="total">${words.length} words</p></section>
    <section><ul class="deck-list">${rows}</ul><button class="credits-link text-action" id="credits">Sources &amp; recordings</button></section></div>`;
  app.querySelectorAll('[data-deck]').forEach(b=>b.onclick=()=>openDeck(b.dataset.deck));
  node('credits').onclick=showCredits;
}
const allowedDirections = name => name==='Nouns'?['de','en','gender','plural']:['de','en'];
const genderLabels = {der:'Masculine',die:'Feminine',das:'Neuter'};
const modePrefixes = {gender:'Gender',plural:'Plural'};
function readHistory() {
  try {
    const value=JSON.parse(localStorage.getItem(historyKey()));
    if (value && allowedDirections(deck).includes(value.direction)
        && Number.isInteger(value.start) && Number.isInteger(value.end) && value.start>=1 && value.end>=value.start) return value;
  } catch {}
  return null;
}
function openDeck(name) {
  if (busy) return;
  deck=name;
  nounCategory=null;
  if (name==='Pronouns') {
    navigate('pronouns-setup',pronounsSetup);
    return;
  }
  if (name==='Nouns') {
    navigate('nouns-index',nounsIndex);
    return;
  }
  previous=readHistory();
  config={direction:previous?.direction??'de',mode:'all',range:''};
  navigate('setup',setup);
}
function nounsIndex() {
  const frequentCount=words.filter(w=>w.deck==='Nouns').length;
  const cats=course.nounCategories??[];
  const rows=[
    `<li><button class="deck-row pronoun-row" data-noun-cat="frequent">
      <div class="pronoun-row-text"><span>Top ${frequentCount} frequently used nouns</span><small>Most common nouns in everyday spoken German</small></div>
      <div class="pronoun-row-meta"><span class="pronoun-count">${frequentCount}</span>${icon('next')}</div></button></li>`,
    ...cats.map(cat=>`<li><button class="deck-row pronoun-row" data-noun-cat="${esc(cat.id)}">
      <div class="pronoun-row-text"><span>${esc(cat.title)}</span><small>${esc(cat.summary)}</small></div>
      <div class="pronoun-row-meta"><span class="pronoun-count">${cat.cards.length}</span>${icon('next')}</div></button></li>`)
  ].join('');
  app.innerHTML=mast(back('Library'))+`<div class="spread">
    <section class="intro"><h1>Nouns</h1><p class="total">${cats.length+1} collections</p></section>
    <section><ul class="deck-list">${rows}</ul></section></div>`;
  app.querySelector('[data-back]').onclick=()=>navigate('library',library);
  app.querySelectorAll('[data-noun-cat]').forEach(btn=>btn.onclick=()=>{
    const id=btn.dataset.nounCat;
    nounCategory=id==='frequent'?null:(cats.find(c=>c.id===id)??null);
    previous=readHistory();
    config={direction:previous?.direction??'de',mode:'all',range:''};
    navigate('setup',setup);
  });
}
function deckTitle() {
  return deck==='Nouns' && nounCategory ? nounCategory.title : deck;
}
function cardsFor(dir=config.direction) {
  let list=deck==='Nouns' && nounCategory ? nounCategory.cards : words.filter(w=>w.deck===deck);
  if (deck==='Nouns' && dir==='gender') list=list.filter(w=>w.detail!=='Plural noun');
  if (deck==='Nouns' && dir==='plural') list=list.filter(w=>w.plural);
  return list.map(w=>({w}));
}
function direction(value,label) {
  return `<label class="direction"><input name="direction" type="radio" value="${value}" ${config.direction===value?'checked':''}><span>${label}</span></label>`;
}
function setup() {
  const isNouns=deck==='Nouns';
  const title=deckTitle();
  const max=cardsFor().length;
  const last=previous && previous.end<=cardsFor(previous.direction).length ? previous:null;
  const lastPrefix=last && isNouns && modePrefixes[last.direction]?`${modePrefixes[last.direction]} · `:'';
  const lastSummary=last?lastPrefix+(last.all?'All cards':`${last.start}–${last.end}`):'';
  const filters=`<fieldset><legend>${isNouns?'Mode':'Direction'}</legend><div class="directions${isNouns?' multi':''}">${direction('de','German → English')}${direction('en','English → German')}${isNouns?direction('gender','Gender')+direction('plural','Plural'):''}</div></fieldset>`;
  const backLabel=isNouns?'Nouns':'Library';
  app.innerHTML=mast(back(backLabel))+`<div class="spread"><section class="intro ${title.length>8?'long':''}">
    <h1>${esc(title)}</h1><p class="total">${max.toLocaleString('en-US')} cards</p></section>
    <form class="setup">${filters}<fieldset><legend>Cards</legend>
    <div class="choice"><label for="all">All ${max.toLocaleString('en-US')} cards</label><input type="radio" name="selection" id="all" value="all"></div>
    <div class="choice"><label for="range-mode">Range</label><input class="range" id="range" aria-label="Card range" aria-describedby="range-error" placeholder="1–${max}" autocomplete="off" value="${esc(config.range)}"><input type="radio" name="selection" id="range-mode" value="range"></div>
    ${last?`<div class="choice"><label for="last">Last selection</label><span class="last">${esc(lastSummary)}</span><input id="last" name="selection" type="radio" value="last"></div>`:''}
    <p class="range-error" id="range-error" aria-live="polite"></p></fieldset>
    <button type="submit" class="primary" id="start"></button></form></div>`;
  app.querySelector('[data-back]').onclick=()=>isNouns?navigate('nouns-index',nounsIndex):navigate('library',library);
  const form=app.querySelector('form');
  form.elements.selection.value=config.mode;
  const leaveHistory=()=>{ if(config.mode==='last') {config.mode='all';form.elements.selection.value='all';} };
  form.querySelectorAll('[name=direction]').forEach(el=>el.onchange=()=>{
    leaveHistory();
    config.direction=el.value;
    if (isNouns) {
      setup();
      app.querySelector(`[name=direction][value="${config.direction}"]`)?.focus();
    } else {
      updateRange();
    }
  });
  form.querySelectorAll('[name=selection]').forEach(el=>el.onchange=()=>{
    config.mode=el.value;
    if (el.value==='last') {
      Object.assign(config,{direction:last.direction,range:last.all?'':`${last.start}–${last.end}`});
      setup();node('last').focus();
    } else {
      if (el.value==='range') node('range').focus();
      updateRange();
    }
  });
  node('range').onfocus=()=>{config.mode='range';form.elements.selection.value='range';updateRange();};
  node('range').oninput=e=>{config.range=e.target.value;updateRange();};
  function selection() {
    if(config.mode==='all') return [1,max];
    if(config.mode==='last') return [last.start,last.end];
    const match=config.range.trim().match(/^(\d+)\s*(?:[-–—]\s*(\d+))?$/);
    if(!match) return null;
    const a=Number(match[1]), b=Number(match[2]??match[1]);
    return a>=1 && b>=a && b<=max?[a,b]:null;
  }
  function updateRange() {
    const range=selection();
    const error=!range&&config.mode==='range'&&config.range.length>0;
    node('range').setAttribute('aria-invalid',String(error));
    node('range-error').textContent=error?`Enter a range from 1 to ${max}, with the smaller number first.`:'';
    node('start').disabled=!range||max===0;
    const n=range?range[1]-range[0]+1:0;
    node('start').textContent=range?`Study ${n.toLocaleString('en-US')} ${n===1?'card':'cards'}`:'Study range';
  }
  form.onsubmit=e=>{
    e.preventDefault();
    const range=selection();
    if (!range||busy) return;
    const [start,end]=range;
    previous={direction:config.direction,start,end,all:config.mode==='all'||(config.mode==='last'&&last.all)};
    try { localStorage.setItem(historyKey(),JSON.stringify(previous)); } catch {}
    const set=cardsFor().slice(start-1,end);
    session={set,order:shuffle(set),index:0,revealed:false,ended:false};
    navigate('study',study);
  };
  updateRange();
}
function shuffle(cards,previousCard) {
  const result=cards.slice();
  for (let i=result.length-1;i>0;i--) {
    const j=Math.floor(Math.random()*(i+1));
    [result[i],result[j]]=[result[j],result[i]];
  }
  if(result.length>1 && result[0]===previousCard) [result[0],result[1]]=[result[1],result[0]];
  return result;
}
function current(){return session.order[session.index];}
function voiceNames() {
  const names=['Original',...Object.keys(course.voices??{})];
  if (!names.includes(activeVoice)) activeVoice='Original';
  return names;
}
function voiceAudioKey(phrase) {
  if (activeVoice!=='Original' && course.voices?.[activeVoice]?.[phrase]) return course.voices[activeVoice][phrase];
  return course.audio[phrase];
}
function study() {
  app.innerHTML=`<section class="study-shell">${mast(back(deckTitle()),'<span class="count" id="count"></span>')}
    <div id="face" class="card-area" aria-live="polite"></div>
    <div class="study-actions"><div class="grading"><button type="button" id="retry" class="secondary" title="Move this card to the end of the round" hidden>Practice again</button>
    ${button('action','Reveal answer')}</div><p class="feedback" id="feedback" role="status"></p></div></section>`;
  app.querySelector('[data-back]').onclick=()=>navigate('setup',setup);
  node('action').onclick=()=>advance();
  node('retry').onclick=()=>advance(true);
  drawCard();
}
function audioControls(text) {
  const names=Object.keys(course.voices??{}).filter(name=>course.voices[name][text]);
  if(!names.length) {
    return `<div class="audio-controls"><button class="speaker" type="button" data-clip="${esc(course.audio[text])}" aria-label="Hear ${esc(text)}" aria-pressed="false">${icon('audio')}</button></div>`;
  }
  const buttons=['Original',...names].map(name=>{
    const key=name==='Original'?course.audio[text]:course.voices[name][text];
    return `<button class="voice-button" type="button" data-voice="${esc(name)}" data-clip="${esc(key)}" aria-label="Hear ${esc(text)}, ${esc(name)}" aria-pressed="false">${icon('audio')}<span>${esc(name)}</span></button>`;
  }).join('');
  return `<div class="audio-controls" role="group" aria-label="Pronunciation voices">${buttons}</div>`;
}
function verbGroupsFor(w) {
  const list=course.groups.filter(g=>w.forms?.[g]?.length);
  if (w.nonfinite && Object.keys(w.nonfinite).length) list.push('Infinitive & participles');
  return list;
}
function verbRowsFor(w,group) {
  if (group==='Infinitive & participles') {
    return Object.entries(w.nonfinite??{}).map(([label,value])=>({label,variants:[value],wideLabel:true}));
  }
  return (w.forms?.[group]??[]).map(([subject,variants])=>{
    let label=subject;
    if (group!=='Imperative' && subject==='er') label='er/sie/es';
    if (group!=='Imperative' && subject==='sie') label='sie/Sie';
    return {label,variants,wideLabel:false};
  });
}
function renderVerbPanel(w) {
  const panel=node('verb-panel');
  if (!panel || !w.forms) return;
  const groups=verbGroupsFor(w);
  if (!groups.includes(verbGroup)) verbGroup=groups[0];
  const voices=voiceNames();
  const voiceButtons=voices.map(name=>`<button type="button" class="voice-button voice-toggle" data-voice-select="${esc(name)}" aria-pressed="${name===activeVoice?'true':'false'}">${icon('audio')}<span>${esc(name)}</span></button>`).join('');
  panel.innerHTML=`<div class="verb-panel-head">
      <div class="verb-panel-left">
        <select id="verb-group" class="verb-select" aria-label="Tense or mood">${groups.map(g=>`<option${g===verbGroup?' selected':''}>${esc(g)}</option>`).join('')}</select>
        <span class="verb-count" id="verb-count"></span>
      </div>
      <div class="verb-panel-controls">
        <div class="verb-voices" role="group" aria-label="Conjugation voice">${voiceButtons}</div>
        <button type="button" class="secondary" id="verb-toggle">Reveal all</button>
      </div>
    </div>
    <div id="conj-grid" class="conj-grid"></div>`;
  node('verb-group').onchange=async e=>{
    stopAudio();
    verbGroup=e.target.value;
    const grid=node('conj-grid');
    await fade(grid,[{opacity:1},{opacity:0}],duration('control')*.6);
    renderVerbGrid(w);
    await fade(grid,[{opacity:0},{opacity:1}],duration('control'));
  };
  panel.querySelectorAll('[data-voice-select]').forEach(btn=>btn.onclick=()=>{
    activeVoice=btn.dataset.voiceSelect;
    stopAudio();
    panel.querySelectorAll('[data-voice-select]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.voiceSelect===activeVoice?'true':'false'));
  });
  node('verb-toggle').onclick=()=>{
    const cells=[...panel.querySelectorAll('.conj-cell')];
    const hasCovered=cells.some(c=>c.dataset.revealed!=='true');
    stopAudio();
    cells.forEach(c=>setCellRevealed(c,hasCovered,hasCovered));
    updateVerbStatus();
  };
  renderVerbGrid(w);
}
function renderVerbGrid(w) {
  const grid=node('conj-grid');
  if (!grid) return;
  const rows=verbRowsFor(w,verbGroup);
  const wide=rows.some(r=>r.wideLabel);
  const renderRow=row=>{
    const cells=row.variants.map(phrase=>`<button type="button" class="pcell conj-cell" data-phrase="${esc(phrase)}" data-label="${esc(verbGroup)} · ${esc(row.label)}" data-revealed="false" aria-pressed="false" aria-label="Reveal ${esc(verbGroup)} · ${esc(row.label)}">
      <span class="pcell-word" lang="de">${esc(phrase)}</span>${icon('audio')}</button>`).join('');
    return `<div class="conj-row${wide?' wide-label':''}"><span class="conj-subject">${esc(row.label)}</span><div class="conj-cells">${cells}</div></div>`;
  };
  const split=rows.length>3?Math.ceil(rows.length/2):rows.length;
  const cols=rows.length>3?[rows.slice(0,split),rows.slice(split)]:[rows];
  grid.classList.toggle('single-col',cols.length===1);
  grid.innerHTML=cols.map(col=>`<div class="conj-col">${col.map(renderRow).join('')}</div>`).join('');
  grid.querySelectorAll('.conj-cell').forEach(cell=>{
    cell.onclick=e=>{
      if (cell.dataset.revealed!=='true') {
        setCellRevealed(cell,true,true);
        updateVerbStatus();
      } else if (e.shiftKey) {
        if (playingControl===cell) stopAudio();
        setCellRevealed(cell,false,false);
        updateVerbStatus();
      } else {
        play(cell,voiceAudioKey(cell.dataset.phrase));
      }
    };
  });
  updateVerbStatus();
}
function updateVerbStatus() {
  const panel=node('verb-panel');
  if (!panel) return;
  const cells=[...panel.querySelectorAll('.conj-cell')];
  const revealed=cells.filter(c=>c.dataset.revealed==='true').length;
  const count=node('verb-count');
  if (count) count.textContent=`${revealed} / ${cells.length}`;
  const toggle=node('verb-toggle');
  if (toggle) toggle.textContent=revealed===cells.length?'Hide all':'Reveal all';
}
function drawCard() {
  const card=current(), w=card.w;
  const genderMode=deck==='Nouns' && config.direction==='gender';
  const pluralMode=deck==='Nouns' && config.direction==='plural';
  const reverse=config.direction==='en';
  let cue='', prompt=w.de, answer=w.en, detail=w.detail??'', promptLang='de', answerLang='en', audioText=w.de, visibleAudio=true;
  if (genderMode) {
    cue=`Gender · ${w.en}`;
    prompt=w.word;
    answer=w.de;
    detail=genderLabels[w.de.split(' ')[0]]??'';
    answerLang='de';
    audioText=w.de;
    visibleAudio=false;
  } else if (pluralMode) {
    cue=`Plural · ${w.en}`;
    prompt=w.de;
    answer=w.plural;
    detail='';
    answerLang='de';
    audioText=w.plural;
    visibleAudio=false;
  } else if (reverse) {
    prompt=w.en;
    answer=w.de;
    promptLang='en';
    answerLang='de';
    visibleAudio=false;
  }
  const mediaId=course.media?.[w.de];
  const mediaMarkup=mediaId?`<figure class="card-media${w.forms?' compact':''}"><img src="media/${esc(mediaId)}" alt="" loading="eager" decoding="async"></figure>`:'';
  node('count').textContent=`${session.index} / ${session.set.length} recalled`;
  const wordSize=Math.min(12,Math.max(4.5,120/Math.max(9,prompt.length)));
  const mobileSize=Math.min(15,Math.max(8,152/Math.max(8,prompt.length)));
  node('face').innerHTML=`<div class="word-wrap">${cue?`<p class="cue">${esc(cue)}</p>`:''}
    <h1 class="word" lang="${promptLang}" style="--word-size:${wordSize}vw;--mobile-word:${mobileSize}vw">${esc(prompt)}</h1>
    ${visibleAudio?audioControls(audioText):''}
    <div class="answer-slot"><div id="answer" hidden><p class="answer" lang="${answerLang}">${esc(answer)}</p>
    ${detail?`<p class="detail">${esc(detail)}</p>`:''}
    ${!visibleAudio?audioControls(audioText):''}${mediaMarkup}</div></div>
    ${w.forms?'<section id="verb-panel" class="verb-panel" aria-label="Verb conjugations" hidden></section>':''}</div>`;
  node('face').querySelector('.card-media img')?.addEventListener('error',e=>e.currentTarget.parentElement.remove());
  node('retry').hidden=true;
  node('action').textContent='Reveal answer';
  node('feedback').textContent='';
  node('face').querySelectorAll('[data-clip]').forEach(control=>control.onclick=()=>{
    if (control.dataset.voice) {
      activeVoice=control.dataset.voice;
      node('verb-panel')?.querySelectorAll('[data-voice-select]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.voiceSelect===activeVoice?'true':'false'));
    }
    play(control,control.dataset.clip);
  });
  if (w.forms) renderVerbPanel(w);
}
async function play(control,key) {
  const toggle=control.getAttribute('aria-pressed')==='true';
  stopAudio();
  if(toggle) return;
  const status=node('feedback');
  if(status) status.textContent='';
  const audio=new Audio('audio/'+key);
  player=audio;
  playingControl=control;
  control.setAttribute('aria-pressed','true');
  audio.onended=()=>{if(player===audio) stopAudio();};
  const failed=()=>{if(player===audio){stopAudio();if(status) status.textContent='Recording unavailable. Try again.';}};
  audio.onerror=failed;
  try { await audio.play(); } catch { failed(); }
}
async function advance(retry=false) {
  if (busy||sheet.open) return;
  if (session.ended) {
    const last=current();
    session.order=shuffle(session.set,last);session.index=0;session.ended=false;session.revealed=false;
    await navigate('study',study);return;
  }
  busy=true;
  try {
    if (!session.revealed) {
      session.revealed=true;
      node('answer').hidden=false;
      const panel=node('verb-panel');
      if (panel) panel.hidden=false;
      node('retry').hidden=false;
      node('action').textContent='Got it';
      const anims=[fade(node('answer'),[{opacity:0,transform:'translateY(4px)'},{opacity:1,transform:'translateY(0)'}],duration('reveal'))];
      if (panel) anims.push(fade(panel,[{opacity:0,transform:'translateY(4px)'},{opacity:1,transform:'translateY(0)'}],duration('reveal')));
      await Promise.all(anims);
    } else {
      stopAudio();
      const half=duration('turn')/2;
      await fade(node('face'),[{opacity:1},{opacity:0}],half);
      if(retry) {
        const [missed]=session.order.splice(session.index,1);
        session.order.push(missed);
        session.revealed=false;
        drawCard();
        node('action').focus({preventScroll:true});
        node('feedback').textContent=session.index===session.order.length-1?'One card left. Try it again.':'Moved to the end of this round.';
      } else if(session.index===session.order.length-1) {
        session.ended=true;
        node('count').textContent=`${session.set.length} / ${session.set.length} recalled`;
        node('face').innerHTML=`<div class="round-end"><h1>Round complete</h1><p>${session.set.length} ${session.set.length===1?'card':'cards'} recalled</p></div>`;
        node('feedback').textContent='';node('retry').hidden=true;
        node('action').textContent='Shuffle again';
      } else {
        session.index++;session.revealed=false;drawCard();
      }
      await fade(node('face'),[{opacity:0},{opacity:1}],half);
    }
  } finally {busy=false;}
}
function openSheet(title,content) {
  sheet.innerHTML=`<div class="sheet-top"><h2 id="sheet-title">${esc(title)}</h2><button aria-label="Close dialog" id="close">Close</button></div>${content}`;
  sheet.showModal();
  node('close').onclick=closeSheet;
  sheet.scrollTop=0;
  fade(sheet,[{opacity:0},{opacity:1}],duration('control'));
}
async function closeSheet() {
  if(sheet.classList.contains('closing')) return;
  sheet.classList.add('closing');
  stopAudio();
  await fade(sheet,[{opacity:1},{opacity:0}],duration('control'));
  sheet.close();
  sheet.classList.remove('closing');
}
sheet.addEventListener('cancel',event=>{event.preventDefault();closeSheet();});
function showCredits() {
  openSheet('Sources',`<ul class="credit-list">
    <li>Spoken frequency · Leibniz Institute for the German Language, FOLK via Lexical Explorer.</li>
    <li>Word forms · Wiktionary contributors, via Kaikki / Wiktextract (CC BY-SA).</li>
    <li>Pronunciation · Wikimedia Commons, Piper (Thorsten), and Silero German (Eva and Bernd).</li>
    <li>Photographs · Wikimedia Commons contributors (open-license photography).</li>
    <li>Type · Instrument Serif and Instrument Sans, SIL Open Font License.</li>
    <li><a href="credits.html" target="_blank" rel="noopener">View source links and individual recording credits</a></li></ul>`);
}
function countGroupCells(group) {
  return group.tables.reduce((sum,t)=>sum+t.rows.reduce((rSum,r)=>rSum+r.cells.filter(Boolean).length,0),0);
}
function pronounsSetup() {
  const groups=course.pronouns??[];
  const totalForms=groups.reduce((sum,g)=>sum+countGroupCells(g),0);
  const rows=groups.map(g=>{
    const count=countGroupCells(g);
    return `<li><button class="deck-row pronoun-row" data-group="${esc(g.id)}">
      <div class="pronoun-row-text"><span>${esc(g.title)}</span><small>${esc(g.summary)}</small></div>
      <div class="pronoun-row-meta"><span class="pronoun-count">${count}</span>${icon('next')}</div></button></li>`;
  }).join('');
  app.innerHTML=mast(back('Library'))+`<div class="spread">
    <section class="intro"><h1>Pronouns</h1><p class="total">${groups.length} groups · ${totalForms} forms</p></section>
    <section><ul class="deck-list">${rows}</ul></section></div>`;
  app.querySelector('[data-back]').onclick=()=>navigate('library',library);
  app.querySelectorAll('[data-group]').forEach(btn=>btn.onclick=()=>{
    pronounGroupId=btn.dataset.group;
    navigate('pronouns',pronounsStudy);
  });
}
function pronounsStudy() {
  const groups=course.pronouns??[];
  const voices=voiceNames();
  const tabs=groups.map(g=>`<button type="button" class="pronoun-tab" data-tab="${esc(g.id)}" aria-current="${g.id===pronounGroupId?'true':'false'}">${esc(g.title)}</button>`).join('');
  const voiceButtons=voices.map(name=>`<button type="button" class="voice-button pronoun-voice" data-voice="${esc(name)}" aria-pressed="${name===activeVoice?'true':'false'}">${icon('audio')}<span>${esc(name)}</span></button>`).join('');
  app.innerHTML=`<section class="pronoun-shell">${mast(back('Pronouns'),'<span class="count" id="pronoun-count"></span>')}
    <nav class="pronoun-tabs" aria-label="Pronoun categories">${tabs}</nav>
    <div class="pronoun-toolbar">
      <div class="pronoun-heading"><h1 id="pronoun-title"></h1><p class="pronoun-summary" id="pronoun-summary"></p></div>
      <div class="pronoun-controls">
        <div class="pronoun-voices" role="group" aria-label="Playback voice">${voiceButtons}</div>
        <div class="pronoun-actions">
          <button type="button" class="secondary" id="pronoun-step">Random cell</button>
          <button type="button" class="secondary" id="pronoun-toggle">Reveal all</button>
        </div>
      </div>
    </div>
    <p class="feedback" id="feedback" role="status"></p>
    <div id="pronoun-body" class="pronoun-body"></div></section>`;
  app.querySelector('[data-back]').onclick=()=>navigate('pronouns-setup',pronounsSetup);
  app.querySelectorAll('[data-tab]').forEach(tab=>tab.onclick=async()=>{
    if (busy || tab.dataset.tab===pronounGroupId) return;
    stopAudio();
    pronounGroupId=tab.dataset.tab;
    app.querySelectorAll('[data-tab]').forEach(t=>t.setAttribute('aria-current',t.dataset.tab===pronounGroupId?'true':'false'));
    const body=node('pronoun-body');
    await fade(body,[{opacity:1},{opacity:0}],duration('control')*.6);
    renderPronounGroup();
    await fade(body,[{opacity:0},{opacity:1}],duration('control'));
  });
  app.querySelectorAll('.pronoun-voice').forEach(btn=>btn.onclick=()=>{
    activeVoice=btn.dataset.voice;
    stopAudio();
    app.querySelectorAll('.pronoun-voice').forEach(b=>b.setAttribute('aria-pressed',b.dataset.voice===activeVoice?'true':'false'));
  });
  node('pronoun-step').onclick=()=>stepPronounDrill();
  node('pronoun-toggle').onclick=()=>{
    const cells=[...app.querySelectorAll('.pcell')];
    const hasCovered=cells.some(c=>c.dataset.revealed!=='true');
    clearPronounFocus();
    stopAudio();
    cells.forEach(c=>setCellRevealed(c,hasCovered,false));
    updatePronounStatus();
  };
  renderPronounGroup();
}
function renderPronounGroup() {
  const group=(course.pronouns??[]).find(g=>g.id===pronounGroupId)??course.pronouns[0];
  pronounFocus=null;
  node('pronoun-title').textContent=group.title;
  node('pronoun-summary').textContent=group.summary;
  node('feedback').textContent='';
  node('pronoun-body').innerHTML=group.tables.map((table,ti)=>{
    const cols=table.columns.map((col,ci)=>
      `<th scope="col"><button type="button" class="phead-btn" data-toggle-col="${ti}:${ci}" title="Reveal or hide column">
        <span>${esc(col.label)}</span>${col.sub?`<small>${esc(col.sub)}</small>`:''}</button></th>`).join('');
    const rows=table.rows.map((row,ri)=>{
      const cells=row.cells.map((phrase,ci)=>{
        if (!phrase) return `<td class="pcell-empty" aria-label="Not used">—</td>`;
        const colLabel=table.columns[ci].label;
        return `<td><button type="button" class="pcell" data-table="${ti}" data-row="${ri}" data-col="${ci}" data-phrase="${esc(phrase)}" data-label="${esc(row.label)} · ${esc(colLabel)}" data-revealed="false" aria-pressed="false" aria-label="Reveal ${esc(row.label)} · ${esc(colLabel)}">
          <span class="pcell-word" lang="de">${esc(phrase)}</span>${icon('audio')}</button></td>`;
      }).join('');
      return `<tr><th scope="row"><button type="button" class="phead-btn prow-btn" data-toggle-row="${ti}:${ri}" title="Reveal or hide row">
        <span>${esc(row.label)}</span>${row.sub?`<small>${esc(row.sub)}</small>`:''}</button></th>${cells}</tr>`;
    }).join('');
    const tableClass=table.columns.length===1?'pronoun-table compact':'pronoun-table wide';
    return `<section class="pronoun-section"><div class="pronoun-section-head"><h2>${esc(table.title)}</h2>${table.note?`<p>${esc(table.note)}</p>`:''}</div>
      <div class="pronoun-table-wrap"><table class="${tableClass}"><thead><tr><th scope="col" class="pcorner">Meaning</th>${cols}</tr></thead><tbody>${rows}</tbody></table></div></section>`;
  }).join('');
  app.querySelectorAll('.pcell').forEach(cell=>{
    cell.onclick=e=>{
      if (cell.dataset.revealed!=='true') {
        if (pronounFocus===cell) clearPronounFocus();
        setCellRevealed(cell,true,true);
        updatePronounStatus();
      } else if (e.shiftKey) {
        if (playingControl===cell) stopAudio();
        setCellRevealed(cell,false,false);
        updatePronounStatus();
      } else {
        play(cell,voiceAudioKey(cell.dataset.phrase));
      }
    };
  });
  app.querySelectorAll('[data-toggle-row]').forEach(btn=>btn.onclick=()=>{
    const [ti,ri]=btn.dataset.toggleRow.split(':');
    const cells=[...app.querySelectorAll(`.pcell[data-table="${ti}"][data-row="${ri}"]`)];
    const reveal=cells.some(c=>c.dataset.revealed!=='true');
    if (pronounFocus && cells.includes(pronounFocus)) clearPronounFocus();
    cells.forEach(c=>setCellRevealed(c,reveal,reveal));
    updatePronounStatus();
  });
  app.querySelectorAll('[data-toggle-col]').forEach(btn=>btn.onclick=()=>{
    const [ti,ci]=btn.dataset.toggleCol.split(':');
    const cells=[...app.querySelectorAll(`.pcell[data-table="${ti}"][data-col="${ci}"]`)];
    const reveal=cells.some(c=>c.dataset.revealed!=='true');
    if (pronounFocus && cells.includes(pronounFocus)) clearPronounFocus();
    cells.forEach(c=>setCellRevealed(c,reveal,reveal));
    updatePronounStatus();
  });
  updatePronounStatus();
}
function setCellRevealed(cell,reveal,animate) {
  const changed=cell.dataset.revealed!==String(reveal);
  cell.dataset.revealed=String(reveal);
  if (reveal) {
    cell.setAttribute('aria-label',`Hear ${cell.dataset.phrase} (${cell.dataset.label})`);
    if (animate && changed) {
      const word=cell.querySelector('.pcell-word');
      fade(word,[{opacity:0,transform:'translateY(4px)'},{opacity:1,transform:'translateY(0)'}],duration('reveal'));
    }
  } else {
    cell.setAttribute('aria-pressed','false');
    cell.setAttribute('aria-label',`Reveal ${cell.dataset.label}`);
  }
}
function clearPronounFocus() {
  if (pronounFocus) {
    pronounFocus.removeAttribute('data-focused');
    pronounFocus=null;
  }
}
function updatePronounStatus() {
  const cells=[...app.querySelectorAll('.pcell')];
  const revealed=cells.filter(c=>c.dataset.revealed==='true').length;
  node('pronoun-count').textContent=`${revealed} / ${cells.length} revealed`;
  const allRevealed=revealed===cells.length;
  node('pronoun-toggle').textContent=allRevealed?'Hide all':'Reveal all';
  const step=node('pronoun-step');
  if (allRevealed) {
    step.textContent='Reset table';
  } else if (pronounFocus && pronounFocus.dataset.revealed!=='true') {
    step.textContent='Reveal cell';
  } else {
    step.textContent='Random cell';
  }
}
function stepPronounDrill() {
  const cells=[...app.querySelectorAll('.pcell')];
  const covered=cells.filter(c=>c.dataset.revealed!=='true');
  if (!covered.length) {
    clearPronounFocus();
    stopAudio();
    cells.forEach(c=>setCellRevealed(c,false,false));
    updatePronounStatus();
    return;
  }
  if (pronounFocus && pronounFocus.dataset.revealed!=='true') {
    const target=pronounFocus;
    clearPronounFocus();
    setCellRevealed(target,true,true);
    play(target,voiceAudioKey(target.dataset.phrase));
    updatePronounStatus();
    return;
  }
  clearPronounFocus();
  const pick=covered[Math.floor(Math.random()*covered.length)];
  pronounFocus=pick;
  pick.setAttribute('data-focused','true');
  pick.scrollIntoView({block:'nearest',behavior:duration('control')?'smooth':'auto'});
  updatePronounStatus();
}
document.addEventListener('keydown',e=>{
  if(sheet.open||e.altKey||e.ctrlKey||e.metaKey) return;
  if(e.code==='Space' && screen==='study' && (e.target===document.body||e.target===node('action')||!e.target.closest('button,input,select,a'))) {
    e.preventDefault();if(!e.repeat) advance();
  }
  if(e.code==='Space' && screen==='pronouns' && (e.target===document.body||e.target===node('pronoun-step')||!e.target.closest('button,input,select,a'))) {
    e.preventDefault();if(!e.repeat) stepPronounDrill();
  }
  if(e.key==='Escape'&&!busy && screen!=='library') {
    e.preventDefault();
    if (screen==='study') navigate('setup',setup);
    else if (screen==='setup' && deck==='Nouns') navigate('nouns-index',nounsIndex);
    else if (screen==='pronouns') navigate('pronouns-setup',pronounsSetup);
    else navigate('library',library);
  }
});
try {
  const response=await fetch('data/course.json');
  if(!response.ok) throw new Error('Course unavailable');
  course=await response.json();
  words=pilot?course.words.filter(w=>course.pilot.includes(w.word)):course.words;
  library();
  setInterval(()=>fetch('health',{cache:'no-store'}).catch(()=>{}),25000);
} catch {
  app.innerHTML='<h1>Library unavailable</h1><p>Reopen Deutsch using the desktop launcher.</p>';
}
