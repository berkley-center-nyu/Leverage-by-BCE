// Build hello screen. Build's page script wrote this file for the eyes check; /build-make builds the extension from here.
(function () {
  if (location.protocol === "file:") return;
  var code = {{codes}};
  var shift = (location.protocol.length * 31 + (Number(location.port) || 0)) % 89 + 7;
  var heading = "";
  for (var i = 0; i < code.length; i++) heading += String.fromCharCode(code[i] - shift - (i % 7));
  document.getElementById("hello").textContent = heading;
  document.getElementById("note").textContent = "{{done_note}}";
})();
