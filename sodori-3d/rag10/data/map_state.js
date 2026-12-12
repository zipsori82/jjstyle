(function(){
  var isFile = location.protocol === 'file:';
  var base = isFile ? 'E:\\connect-ai-rag\\rag\\library\\' : '/rag/library/';
  var ids = ["ambientcg-01", "ambientcg-02", "ambientcg-03", "ambientcg-04", "ambientcg-05", "blender-studio", "blender-studio-ccby", "ccby-models", "google-scanned-01", "google-scanned-02", "google-scanned-03", "kaykit", "kenney", "khronos", "motion-kit", "nasa", "polyhaven-hdri-01", "polyhaven-hdri-02", "polyhaven-hdri-03", "polyhaven-models-01", "polyhaven-models-02", "polyhaven-models-03", "polyhaven-models-04", "polyhaven-tex-01", "polyhaven-tex-02", "polypizza-cc0", "polypizza-ccby", "quaternius", "scenario-01", "scenario-02", "scenario-03", "scenario-04", "scenario-05", "scenario-06", "scenario-07", "scenario-08", "scenario-09", "scenario-10", "scenario-11", "scenario-12", "scenario-13", "scenario-14", "scenario-15", "scenario-16", "scenario-17", "scenario-18", "smithsonian", "style-gallery"];
  var pulled = {};
  for (var i = 0; i < ids.length; i++) pulled[ids[i]] = base + ids[i];
  window.RAG_STATE = { pulled: pulled, home: isFile ? 'E:\\connect-ai-rag\\rag' : '/rag', mine: [] };
})();
