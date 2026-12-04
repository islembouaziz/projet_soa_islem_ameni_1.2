"""Browser validation. Real SOAP/REST requests; mocked speech only for lifecycle tests."""
from pathlib import Path
import json
import os
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'tests'/'artifacts'
ART.mkdir(parents=True,exist_ok=True)
cached=list((Path(os.environ.get('LOCALAPPDATA',''))/'ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'))
CHROME=os.environ.get('CALCEO_CHROMIUM') or (str(sorted(cached)[-1]) if cached else None)
URL='http://127.0.0.1:8100'
MOCK_SPEECH=r"""
window.__speech=[];
class Utterance {constructor(text){this.text=text;}}
class Synth extends EventTarget {
  constructor(){super();this.timer=null;this.item=null;this.paused=false;}
  getVoices(){return [{name:'Voix française de test',lang:'fr-FR',voiceURI:'test-fr',localService:true}];}
  speak(item){this.item=item;window.__speech.push({text:item.text,rate:item.rate,lang:item.lang});item.onstart?.();this.timer=setTimeout(()=>{this.item=null;item.onend?.();},140);}
  pause(){this.paused=true;clearTimeout(this.timer);}
  resume(){this.paused=false;const item=this.item;if(item)this.timer=setTimeout(()=>{this.item=null;item.onend?.();},140);}
  cancel(){clearTimeout(this.timer);this.item=null;this.paused=false;}
}
Object.defineProperty(window,'speechSynthesis',{value:new Synth(),configurable:true});
Object.defineProperty(window,'SpeechSynthesisUtterance',{value:Utterance,configurable:true});
"""

def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal page overflow'

def main():
    report={'checks':[],'speech_audio_listened':False,'speech_lifecycle':'mocked Web Speech API; no claim of listening to native audio'}
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1300})
        page.on('pageerror',lambda error:errors.append(str(error)))
        calls=[]
        page.on('request',lambda request:calls.append(request.url))
        page.goto(URL)
        page.locator('#calculateButton').click()
        expect(page.locator('#result')).to_have_text('56')
        assert any(':7100/CalculatorService' in call for call in calls)
        expect(page.locator('#resultRoute')).to_contain_text('SOAP')
        page.screenshot(path=str(ART/'calculatrice-desktop.png'),full_page=True,animations='disabled')
        report['native_french_voices']=page.evaluate("speechSynthesis.getVoices().filter(v=>/^fr(?:[-_]|$)/i.test(v.lang)).map(v=>v.name)")
        if report['native_french_voices']:
            page.evaluate("""() => {
                window.__nativeVoice={started:false,ended:false,error:null};
                const speak=speechSynthesis.speak.bind(speechSynthesis);
                speechSynthesis.speak=u=>{
                    u.addEventListener('start',()=>window.__nativeVoice.started=true);
                    u.addEventListener('end',()=>window.__nativeVoice.ended=true);
                    u.addEventListener('error',e=>window.__nativeVoice.error=e.error);
                    speak(u);
                };
            }""")
            page.locator('#speakResult').click()
            try: page.wait_for_function('window.__nativeVoice.ended || window.__nativeVoice.error',timeout=12000)
            except Exception: pass
            report['native_voice_events']=page.evaluate('window.__nativeVoice')
            page.locator('#stopVoice').click()
        report['checks'].append('Browser SOAP: 8 x 7 = 56 through the real Java service')
        page.locator('label:has(input[name="route"][value="rest"])').click()
        page.locator('#numberA').fill('0,1');page.locator('#numberB').fill('0,2')
        page.locator('label:has(input[name="operation"][value="add"])').click()
        page.locator('#numberB').press('Enter')
        expect(page.locator('#result')).to_have_text('0,3')
        expect(page.locator('#resultRoute')).to_contain_text('REST')
        report['checks'].append('Browser REST: comma inputs and Enter submit return exact 0.3')
        page.locator('#numberB').fill('0')
        page.locator('label:has(input[name="operation"][value="divide"])').click()
        page.locator('#calculateButton').click()
        expect(page.locator('#error')).to_contain_text('division par zéro')
        expect(page.locator('#speakResult')).to_be_disabled()
        report['checks'].append('Failed calculation clears result and cannot be narrated as success')
        page.set_viewport_size({'width':390,'height':844});no_overflow(page)
        page.screenshot(path=str(ART/'calculatrice-mobile.png'),full_page=True,animations='disabled')
        report['checks'].append('Responsive calculator at 390px, no horizontal overflow')

        voiced=browser.new_context(viewport={'width':1440,'height':1200})
        voiced.add_init_script(MOCK_SPEECH)
        player=voiced.new_page();player.on('pageerror',lambda error:errors.append(str(error)))
        player.goto(URL+'/presentation.html')
        expect(player.locator('#stage')).to_have_attribute('data-scene','0')
        player.locator('#play').click();expect(player.locator('#play')).to_have_text('Pause')
        player.locator('#play').click();expect(player.locator('#play')).to_have_text('Reprendre')
        player.wait_for_timeout(1000)
        expect(player.locator('#stage')).to_have_attribute('data-scene','0')
        player.locator('#play').click()
        expect(player.locator('#stage')).to_have_attribute('data-scene','1',timeout=6000)
        player.locator('#stop').click()
        index=player.locator('#stage').get_attribute('data-scene')
        player.wait_for_timeout(1000)
        expect(player.locator('#stage')).to_have_attribute('data-scene',index)
        report['checks'].append('Narration: play, pause, resume, onend advance, stop without stale advance')
        for _ in range(9):player.locator('#next').click()
        expect(player.locator('#stage')).to_have_attribute('data-scene','10')
        no_overflow(player)
        player.screenshot(path=str(ART/'presentation-conception.png'),full_page=True,animations='disabled')
        assert player.locator('[data-stage="8"]').evaluate('(g)=>getComputedStyle(g).visibility')=='visible'
        image=browser.new_page(viewport={'width':1600,'height':900},device_scale_factor=2)
        image.goto(URL+'/assets/conception.svg')
        image.screenshot(path=str(ROOT/'docs'/'conception.png'),animations='disabled')
        image.close()
        report['checks'].append('All nine architecture stages reach the completed conception diagram')
        player.locator('.preferences summary').click()
        player.locator('[data-rate]').fill('1.15')
        player.locator('#auto').uncheck()
        player.locator('#replay').click()
        expect(player.locator('#play')).to_have_text('Écouter',timeout=6000)
        assert player.evaluate('window.__speech.at(-1).rate')==1.15
        report['checks'].append('French voice selection and narration speed are applied')
        for _ in range(3):player.locator('#next').click()
        expect(player.locator('#next')).to_be_disabled()
        expect(player.locator('#caption')).to_contain_text('Merci pour votre attention')
        player.set_viewport_size({'width':390,'height':844});no_overflow(player)

        player.set_viewport_size({'width':1440,'height':1200})
        house=ROOT.parent/'presentation'/'HouseIQ_narre.html'
        if house.exists():
            player.goto(house.as_uri())
            expect(player.locator('#counter')).to_contain_text('/ 17')
            for _ in range(3):player.locator('#next').click()
            expect(player.locator('[data-stage="1"]').first).to_have_css('visibility','hidden')
            player.locator('#next').click()
            expect(player.locator('[data-stage="1"]').first).to_have_css('visibility','visible')
            player.screenshot(path=str(ART/'houseiq-html.png'),full_page=True,animations='disabled')
            report['checks'].append('HouseIQ standalone HTML: 17 scenes, server-first progressive WSDL reveal')
            for _ in range(12):player.locator('#next').click()
            expect(player.locator('#caption')).to_contain_text('Merci pour votre attention')

        silent=browser.new_context(viewport={'width':1440,'height':1100})
        silent.add_init_script(MOCK_SPEECH+'\nwindow.speechSynthesis.getVoices=()=>[];')
        page2=silent.new_page();page2.goto(URL+'/presentation.html')
        page2.locator('#play').click()
        expect(page2.locator('#play')).to_have_text('Écouter')
        expect(page2.locator('#stage')).to_have_attribute('data-scene','0')
        page2.locator('.preferences summary').click()
        expect(page2.locator('[data-voice-status]')).to_contain_text('Ajoutez une voix française')
        report['checks'].append('Missing French voice: text stays usable and presentation does not auto-run')
        browser.close()
    assert not errors,errors
    report['page_errors']=errors
    (ART/'browser-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report,indent=2,ensure_ascii=True))

if __name__=='__main__': main()
