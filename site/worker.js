// Runs the speech model away from the page so the buttons stay responsive.
import { pipeline } from 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2/dist/transformers.min.js';

const MODEL = 'shamim1122/whisper-small-bangla-onnx';
const REVISION = 'b8430ee6d3da6fc074d77c5396969bc412a17f10';
let transcriber;

async function load() {
  const files = new Map();
  transcriber = await pipeline('automatic-speech-recognition', MODEL, {
    dtype: 'q8',
    device: 'wasm',
    revision: REVISION,
    progress_callback: event => {
      if (event.status !== 'progress' || !event.total) return;
      files.set(event.file, event);
      let loaded = 0;
      let total = 0;
      for (const file of files.values()) { loaded += file.loaded; total += file.total; }
      postMessage({ type: 'progress', loaded, total });
    },
  });
  postMessage({ type: 'ready' });
}

async function transcribe(pieces) {
  for (const [index, piece] of pieces.entries()) {
    const { text } = await transcriber(piece, { language: 'bengali', task: 'transcribe' });
    postMessage({ type: 'piece', text: text.trim(), done: index + 1, count: pieces.length });
  }
  postMessage({ type: 'done' });
}

onmessage = async ({ data }) => {
  try {
    await (data.type === 'load' ? load() : transcribe(data.pieces));
  } catch (error) {
    postMessage({ type: 'error', during: data.type, detail: String(error) });
  }
};
