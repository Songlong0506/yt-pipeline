// Khởi động trang — nạp sau cùng, khi mọi file khác đã định nghĩa xong.
// ------------------------------------------------------------------ khởi động
document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key === "s") { e.preventDefault(); save(); } });
window.addEventListener("beforeunload", (e) => { if (dirty) { e.preventDefault(); e.returnValue = ""; } });
(async () => {
  try { await loadEpisodes(); } catch (e) { toast(e.message, true); }
  pollJobs();
  loadIdeas();
  loadCosts();
  loadCalendar();
  loadEvals(true);
  const want = decodeURIComponent(location.hash.slice(1));
  if (want === "ideas") showIdeas();
  else if (want === "costs") showCosts();
  else if (want === "calendar") showCalendar();
  else if (want === "logs") showLogs();
  else if (want === "evals") showEvals();
  else if (want === "models") showModels();
  else if (want === "runs") showRuns();
  else if (want.startsWith("eval/")) openEval(want.slice(5));
  else if (want && EPS.some((e) => e.dir === want)) select(want); else showList();
})();
