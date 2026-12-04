"""Build without Maven, using the bundled, licensed dependency JARs.

The optional --runtime-from argument bootstraps the dependency-only JAR from
the earlier HouseIQ shaded artifact. Its application classes are excluded.
Normal rebuilds use this project's own lib/ directory, or use Maven instead.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOAP = ROOT / "soap-service"

def find_jdk():
    home = os.environ.get("JAVA_HOME")
    candidates = ([Path(home) / "bin" / "javac.exe"] if home else [])
    if shutil.which("javac"):
        candidates.append(Path(shutil.which("javac")))
    candidates.extend(Path("C:/Program Files/Microsoft").glob("jdk-*/bin/javac.exe"))
    for path in candidates:
        if path.exists():
            version = subprocess.run([str(path), "-version"], capture_output=True, text=True, check=True)
            text = version.stdout + version.stderr
            if int(text.strip().split()[1].split(".")[0]) >= 17:
                return path
    raise SystemExit("JDK 17 ou plus requis. Configurez JAVA_HOME ou javac dans PATH.")

def excluded(name):
    upper = name.upper()
    return (name.startswith(("com/houseiq/", "META-INF/maven/com.houseiq/"))
            or upper == "META-INF/MANIFEST.MF"
            or upper.endswith((".SF", ".RSA", ".DSA"))
            or name.endswith("module-info.class"))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-from", type=Path)
    args = parser.parse_args()
    libraries = SOAP / "lib"
    runtime = libraries / "jaxws-runtime-bundle.jar"
    if args.runtime_from:
        with zipfile.ZipFile(args.runtime_from) as source, zipfile.ZipFile(runtime, "w", zipfile.ZIP_DEFLATED) as target:
            for info in source.infolist():
                if not excluded(info.filename):
                    target.writestr(info.filename, source.read(info.filename))
    if not runtime.exists() or not (libraries / "gson-2.13.2.jar").exists():
        raise SystemExit("Dépendances absentes. Utilisez mvn package dans soap-service/.")
    javac = find_jdk()
    classes = SOAP / "target" / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    sources = sorted((SOAP / "src" / "main" / "java").rglob("*.java"))
    classpath = os.pathsep.join(str(p) for p in libraries.glob("*.jar"))
    subprocess.run([str(javac), "--release", "17", "-encoding", "UTF-8", "-cp", classpath,
                    "-d", str(classes), *map(str, sources)], check=True)
    jar = SOAP / "target" / "calculatrice-soap.jar"
    names = set()
    with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nMain-Class: fr.calceo.ws.CalculatorServer\r\n\r\n")
        for lib in sorted(libraries.glob("*.jar")):
            with zipfile.ZipFile(lib) as archive:
                for info in archive.infolist():
                    if excluded(info.filename) or info.filename in names:
                        continue
                    names.add(info.filename)
                    out.writestr(info.filename, archive.read(info.filename))
        for path in classes.rglob("*.class"):
            out.write(path, path.relative_to(classes).as_posix())
    print(f"Built {jar} from {len(sources)} Java source files.")

if __name__ == "__main__":
    main()
