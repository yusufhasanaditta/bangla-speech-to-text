import { decode, split, SAMPLE_RATE } from './audio.js';

const MAX_SECONDS = 300;
const $ = id => document.getElementById(id);
const bangla = number => Math.round(number).toLocaleString('bn-BD');
const say = message => { $('status').textContent = message; };
const setBusy = busy => { $('record').disabled = $('file').disabled = busy; };
let worker = null;
let recorder = null;

function onWorkerMessage({ data }) {
  if (data.type === 'progress') {
    $('bar').value = 100 * data.loaded / data.total;
    say(`মডেল নামছে: ${bangla(data.loaded / 1e6)} MB`);
  } else if (data.type === 'ready') {
    $('load').hidden = $('bar').hidden = true;
    setBusy(false);
    say('প্রস্তুত। এবার বলুন বা ফাইল দিন।');
  } else if (data.type === 'piece') {
    $('text').value = `${$('text').value} ${data.text}`.trim();
    say(`লেখা হচ্ছে: ${bangla(data.done)}/${bangla(data.count)} অংশ`);
  } else if (data.type === 'done') {
    setBusy(false);
    $('copy').disabled = !$('text').value;
    say($('text').value ? 'হয়ে গেছে।' : 'কোনো কথা পাওয়া যায়নি।');
  } else if (data.type === 'error') {
    console.error(data.detail);
    if (data.during === 'load') resetLoad();
    else { setBusy(false); say('লেখা বানানো যায়নি। ছোট অডিও দিয়ে আবার চেষ্টা করুন।'); }
  }
}

function resetLoad() {
  worker?.terminate();
  worker = null;
  $('load').disabled = false;
  $('bar').hidden = true;
  say('মডেল নামানো যায়নি। ইন্টারনেট দেখে আবার চেষ্টা করুন।');
}

async function send(blob) {
  setBusy(true);
  $('text').value = '';
  $('copy').disabled = true;
  say('অডিও পড়া হচ্ছে...');
  let samples;
  try {
    samples = await decode(blob);
  } catch {
    setBusy(false);
    say('এই ফাইলটি অডিও হিসেবে পড়া যাচ্ছে না।');
    return;
  }
  if (samples.length > MAX_SECONDS * SAMPLE_RATE) {
    setBusy(false);
    say('অডিও ৫ মিনিটের বেশি। ছোট অংশ দিন।');
    return;
  }
  say('লেখা হচ্ছে...');
  worker.postMessage({ type: 'transcribe', pieces: split(samples) });
}

$('load').onclick = () => {
  $('load').disabled = true;
  $('bar').hidden = false;
  say('মডেল নামানো শুরু হচ্ছে...');
  worker = new Worker('/worker.js', { type: 'module' });
  worker.onmessage = onWorkerMessage;
  worker.onerror = resetLoad;
  worker.postMessage({ type: 'load' });
};

$('record').onclick = async () => {
  if (recorder) { recorder.stop(); return; }
  setBusy(true);
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    setBusy(false);
    say('মাইক্রোফোন ব্যবহার করা যায়নি। ব্রাউজারে অনুমতি দিন।');
    return;
  }
  const parts = [];
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = event => parts.push(event.data);
  recorder.onstop = () => {
    stream.getTracks().forEach(track => track.stop());
    recorder = null;
    $('record').textContent = 'রেকর্ড শুরু';
    send(new Blob(parts));
  };
  recorder.start();
  $('record').textContent = 'থামান';
  $('record').disabled = false;
  say('শুনছি...');
};
$('file').onchange = event => {
  const file = event.target.files[0];
  event.target.value = '';
  if (file) send(file);
};
$('copy').onclick = async () => {
  try { await navigator.clipboard.writeText($('text').value); say('কপি হয়েছে।'); }
  catch { say('কপি করা যায়নি। লেখাটি বেছে নিয়ে Ctrl+C চাপুন।'); }
};
