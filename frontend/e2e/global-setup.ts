// Generates PDF/DOCX fixtures with the backend's test builders (single source of truth).
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import path from "node:path";

export default function globalSetup() {
  const backendDir = path.resolve(__dirname, "../../backend");
  const out = path.resolve(__dirname, ".fixtures");
  mkdirSync(out, { recursive: true });
  const python =
    process.platform === "win32" ? path.join(backendDir, ".venv", "Scripts", "python.exe") : path.join(backendDir, ".venv", "bin", "python");
  const script = `
import sys, pathlib
from tests.fixtures import make_pdf, make_docx
out = pathlib.Path(sys.argv[1])
lines = ["Photosynthesis converts light energy into chemical energy in green plants.",
         "Carbon dioxide and water become glucose and oxygen during this process.",
         "The Calvin cycle uses ATP and NADPH to fix carbon into sugars for the plant."]
(out / "essay.pdf").write_bytes(make_pdf(lines))
(out / "essay.docx").write_bytes(make_docx(lines))
(out / "fake.pdf").write_bytes(b"MZ\\x90\\x00" * 64)
`;
  execFileSync(python, ["-c", script, out], { cwd: backendDir, stdio: "inherit" });
}
