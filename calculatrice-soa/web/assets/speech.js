/* French browser speech, shared by the calculator and narrated presentations. */
(function () {
  'use strict';
  class FrenchNarrator extends EventTarget {
    constructor() {
      super();
      this.synth = window.speechSynthesis;
      this.supported = !!(this.synth && window.SpeechSynthesisUtterance);
      this.voices = [];
      this.voiceURI = '';
      this.rate = 1;
      this.state = 'idle';
      this.token = 0;
      this.pending = null;
      this.paused = false;
      this.afterResume = null;
      try { this.voiceURI = localStorage.getItem('calceo.voice') || ''; } catch (_) { /* File URLs can forbid storage. */ }
      if (this.supported) this.synth.addEventListener('voiceschanged', () => this.refreshVoices());
      this.refreshVoices();
      window.addEventListener('pagehide', () => this.stop());
    }
    emit(type, detail = {}) { this.dispatchEvent(new CustomEvent(type, { detail })); }
    refreshVoices() {
      this.voices = this.supported ? this.synth.getVoices().filter(v => /^fr(?:[-_]|$)/i.test(v.lang)).sort((a,b) => Number(b.localService)-Number(a.localService)) : [];
      if (!this.voices.some(v => v.voiceURI === this.voiceURI)) this.voiceURI = this.voices[0]?.voiceURI || '';
      this.emit('voices', { voices: this.voices });
    }
    setVoice(uri) {
      this.voiceURI = uri;
      try { localStorage.setItem('calceo.voice', uri); } catch (_) { }
    }
    setState(state) { this.state = state; this.emit('state', { state }); }
    stop() {
      this.token++;
      this.afterResume = null;
      this.paused = false;
      if (this.supported) this.synth.cancel();
      const resolve = this.pending;
      this.pending = null;
      if (resolve) resolve({ status: 'cancelled' });
      this.setState('idle');
    }
    pause() {
      if (this.state !== 'speaking') return;
      this.paused = true; this.synth.pause(); this.setState('paused');
    }
    resume() {
      if (this.state !== 'paused') return;
      this.paused = false; this.synth.resume(); this.setState('speaking');
      if (this.afterResume) { const next = this.afterResume; this.afterResume = null; next(); }
    }
    speak(text) {
      this.stop();
      this.refreshVoices();
      if (!this.supported || !this.voices.length) {
        this.setState('unavailable');
        return Promise.resolve({ status: 'unavailable' });
      }
      const token = this.token;
      // Short chunks avoid Chrome's long-utterance cutoff. Each completes before the next.
      const chunks = [];
      let chunk = '';
      for (const word of text.trim().split(/\s+/)) {
        if ((chunk + ' ' + word).length > 170 && chunk) { chunks.push(chunk); chunk = ''; }
        chunk += (chunk ? ' ' : '') + word;
      }
      if (chunk) chunks.push(chunk);
      return new Promise(resolve => {
        this.pending = resolve;
        let index = 0;
        const finish = status => {
          if (token !== this.token) return;
          this.pending = null;
          this.setState(status === 'ended' ? 'idle' : 'error');
          resolve({ status });
        };
        const next = () => {
          if (token !== this.token) return;
          if (this.paused) { this.afterResume = next; return; }
          if (index >= chunks.length) { finish('ended'); return; }
          const utterance = new SpeechSynthesisUtterance(chunks[index++]);
          this.utterance = utterance; // Keep a reference until onend.
          utterance.voice = this.voices.find(v => v.voiceURI === this.voiceURI) || this.voices[0];
          utterance.lang = utterance.voice.lang || 'fr-FR';
          utterance.rate = this.rate; utterance.pitch = 1; utterance.volume = 1;
          utterance.onstart = () => { if (token === this.token) { this.setState('speaking'); this.emit('caption', { text: utterance.text }); } };
          utterance.onend = next;
          utterance.onerror = event => { if (token === this.token) { this.emit('error', { error: event.error }); finish('error'); } };
          this.setState('speaking');
          this.synth.speak(utterance);
        };
        next();
      });
    }
    bindControls(root = document) {
      const select = root.querySelector('[data-voice]');
      const rate = root.querySelector('[data-rate]');
      const rateLabel = root.querySelector('[data-rate-label]');
      const status = root.querySelector('[data-voice-status]');
      const update = () => {
        if (select) {
          select.replaceChildren();
          for (const voice of this.voices) {
            const option = document.createElement('option');
            option.value = voice.voiceURI;
            option.textContent = `${voice.name} · ${voice.lang}`;
            select.append(option);
          }
          if (!this.voices.length) {
            const option = document.createElement('option'); option.textContent = 'Aucune voix française détectée'; select.append(option);
          }
          select.value = this.voiceURI; select.disabled = !this.voices.length;
        }
        if (status) status.textContent = !this.supported ? 'Ce navigateur ne propose pas de synthèse vocale. Le texte reste disponible.'
          : !this.voices.length ? 'Ajoutez une voix française dans les paramètres de votre système, puis rechargez cette page.'
          : 'Voix française prête. Lancez la lecture quand vous le souhaitez.';
      };
      this.addEventListener('voices', update);
      select?.addEventListener('change', () => this.setVoice(select.value));
      rate?.addEventListener('input', () => {
        this.rate = Number(rate.value);
        if (rateLabel) rateLabel.textContent = `${this.rate.toFixed(2).replace('.', ',')} ×`;
      });
      this.addEventListener('error', () => { if (status) status.textContent = 'La voix a été interrompue par le navigateur. Vous pouvez relancer la lecture.'; });
      update();
    }
  }
  window.FrenchNarrator = FrenchNarrator;
})();
