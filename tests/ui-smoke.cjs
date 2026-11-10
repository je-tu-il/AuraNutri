const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const html=fs.readFileSync('index.html','utf8');const code=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n');
const elements=new Map();function el(){return {value:'',textContent:'',disabled:false,attributes:{},classList:{add(){},remove(){},contains(){return false}},setAttribute(k,v){this.attributes[k]=v},focus(){this.focused=true}}}
const sandbox={tailwind:{},console,setTimeout,clearTimeout,AbortSignal,window:{addEventListener(){},speechSynthesis:{cancel(){}}},navigator:{},document:{getElementById(id){if(!elements.has(id))elements.set(id,el());return elements.get(id)}},Blob,FileReader:class{},fetch:async()=>{throw Error('unexpected network')}};
vm.createContext(sandbox);vm.runInContext(code,sandbox);
(async()=>{assert.equal(vm.runInContext('voiceEnabled',sandbox),false);vm.runInContext('toggleVoice()',sandbox);assert.equal(elements.get('btnVoiceToggle').attributes['aria-pressed'],'true');vm.runInContext('toggleVoice()',sandbox);assert.equal(vm.runInContext('voiceEnabled',sandbox),false);
await vm.runInContext('startVoiceRecording()',sandbox);assert.equal(vm.runInContext('voiceBusy',sandbox),false);assert.match(elements.get('micStatus').textContent,/micro/);
vm.runInContext("isRecordingAudio = true; document.getElementById('chatInput').value = 'Un message dicté';",sandbox);await vm.runInContext('stopAndSendVoice()',sandbox);assert.equal(elements.get('chatInput').value,'Un message dicté');assert.match(elements.get('micStatus').textContent,/Relisez/);assert.equal(elements.get('btnMic').disabled,false);assert.equal(vm.runInContext('isRecordingAudio',sandbox),false);
let released = false, stops = 0;
sandbox.navigator.mediaDevices = {getUserMedia:async()=>({getTracks:()=>[{stop(){released=true}}]})};
sandbox.MediaRecorder = class { static isTypeSupported(){return true} constructor(){this.mimeType='audio/mp4';this.state='inactive'} start(){this.state='recording'} addEventListener(event,fn){this.stopped=fn} stop(){this.state='inactive';stops++;this.ondataavailable({data:new Blob(['recorded-audio'])});this.stopped?.()} };
sandbox.window.SpeechRecognition = class { constructor(){throw Error('Must not open a second microphone')} };
sandbox.FileReader=class {readAsDataURL(){this.result='data:audio/mp4;base64,YXVkaW8=';this.onload()}};
sandbox.fetch=async(url,options)=>{assert.equal(url,'/api/transcribe');assert.equal(JSON.parse(options.body).mime_type,'audio/mp4');assert.equal(released,true);return {ok:true,json:async()=>({text:'Bonjour AURA'})}};
elements.get('chatInput').value='';await vm.runInContext('startVoiceRecording()',sandbox);assert.equal(vm.runInContext('isRecordingAudio',sandbox),true);
await vm.runInContext('stopAndSendVoice()',sandbox);assert.equal(stops,1);assert.equal(released,true);assert.equal(elements.get('chatInput').value,'Bonjour AURA');
elements.get('chatInput').value='';await vm.runInContext('startVoiceRecording()',sandbox);vm.runInContext('cancelVoiceRecording()',sandbox);assert.equal(vm.runInContext('isRecordingAudio',sandbox),false);
sandbox.window.isSecureContext=false;await vm.runInContext('startVoiceRecording()',sandbox);assert.match(elements.get('micStatus').textContent,/HTTPS/);
const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(new Set(ids).size,ids.length,'duplicate IDs');console.log('OK: syntax, audio opt-in, unsupported/HTTP microphone, MP4 recording and final chunk, server transcription, no double microphone, draft review, cleanup, cancellation, unique IDs');})();

