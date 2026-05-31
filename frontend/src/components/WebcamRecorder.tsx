import { useRef, useState, useEffect } from "react";
import { api, videoPlaybackUrl } from "../api/client";
import { usePipelineStore } from "../store/pipelineStore";

export default function WebcamRecorder() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const [recording, setRecording] = useState(false);
  const [blob, setBlob] = useState<Blob | null>(null);
  const [time, setTime] = useState(0);
  const { setVideoId, setStatus, addLog, setPreviewVideoUrl } = usePipelineStore();
  async function startWebcam(){ try{ const stream=await navigator.mediaDevices.getUserMedia({video:{width:1280,height:720},audio:false}); if(videoRef.current) videoRef.current.srcObject=stream; addLog("Webcam started"); }catch(e){ addLog("Cannot access webcam", "error"); }}
  function startRecording(){ const stream=(videoRef.current as any)?.srcObject; if(!stream) return alert("Start webcam first"); chunks.current=[]; const rec=new MediaRecorder(stream,{mimeType:"video/webm"}); recorderRef.current=rec; rec.ondataavailable=e=>chunks.current.push(e.data); rec.onstop=()=>{ const b=new Blob(chunks.current,{type:"video/webm"}); setBlob(b); setPreviewVideoUrl(URL.createObjectURL(b)); setRecording(false); addLog(`Recording saved ${(b.size/1024/1024).toFixed(2)}MB`); }; rec.start(); setRecording(true); setTime(0); setStatus("recording"); addLog("Recording started"); }
  function stopRecording(){ recorderRef.current?.stop(); setStatus("idle"); }
  async function upload(){ if(!blob) return; const fd=new FormData(); fd.append("file", blob, "webcam_recording.webm"); try{ setStatus("uploading"); const r=await api.post("/api/upload/video", fd); setVideoId(r.data.video_id); setPreviewVideoUrl(videoPlaybackUrl(r.data.video_id)); setStatus("idle"); addLog(`Uploaded recording: ${r.data.video_id}`);}catch(e:any){addLog(e.message,"error"); setStatus("error");}}
  useEffect(()=>{ if(!recording) return; const id=setInterval(()=>setTime(t=>t+1),1000); return()=>clearInterval(id);},[recording]);
  return <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
    <h2 className="mb-3 font-bold text-white">Webcam Capture</h2>
    <video ref={videoRef} autoPlay playsInline className="mb-3 aspect-video w-full rounded-xl bg-black"/>
    <div className="grid grid-cols-2 gap-2"><button onClick={startWebcam} className="rounded-xl bg-slate-800 p-3 text-white">Start Camera</button>{recording ? <button onClick={stopRecording} className="rounded-xl bg-red-600 p-3 font-bold text-white">Stop {time}s</button> : <button onClick={startRecording} className="rounded-xl bg-red-600 p-3 font-bold text-white">Record</button>}</div>
    {blob && <button onClick={upload} className="mt-2 w-full rounded-xl bg-green-600 p-3 font-bold text-white">Upload Recording</button>}
  </section>;
}
