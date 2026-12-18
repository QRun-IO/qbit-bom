#!/usr/bin/env python3
"""Test an installed QBit parent in a standalone child with its own revision."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maven", default="mvn")
    parser.add_argument("maven_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    options = args.maven_args
    if options[:1] == ["--"]:
        options = options[1:]
    pom = ET.parse(Path(__file__).resolve().parents[1] / "pom.xml")
    props = pom.find("{*}properties")
    parent = props.findtext("{*}revision")
    core = props.findtext("{*}qqq.version")
    with tempfile.TemporaryDirectory(prefix="qbit-consumer-") as tmp:
        root = Path(tmp)
        (root / "pom.xml").write_text(f"""<project xmlns="http://maven.apache.org/POM/4.0.0">
   <modelVersion>4.0.0</modelVersion>
   <parent>
      <groupId>com.kingsrook</groupId>
      <artifactId>qbit-build-parent</artifactId>
      <version>{parent}</version>
      <relativePath/>
   </parent>
   <groupId>com.example</groupId>
   <artifactId>parent-consumer</artifactId>
   <version>${{revision}}</version>
   <properties><revision>0.1.0-SNAPSHOT</revision></properties>
   <dependencies>
      <dependency>
         <groupId>com.kingsrook.qqq</groupId>
         <artifactId>qqq-backend-core</artifactId>
      </dependency>
   </dependencies>
</project>
""", encoding="utf-8")
        source = root / "src/main/java/com/kingsrook/qbits/probe/Probe.java"
        source.parent.mkdir(parents=True)
        source.write_text("""/*
 * Copyright (c) 2026 QRunIO, LLC
 * SPDX-License-Identifier: Apache-2.0
 */

package com.kingsrook.qbits.probe;


import com.kingsrook.qqq.backend.core.model.data.QRecord;


/** Test the version supplied by the imported BOM. */
public record Probe(QRecord record)
{
}
""", encoding="utf-8")
        command = [args.maven, "-B", "-ntp", *options, "clean", "verify"]
        subprocess.run(command, cwd=root, check=True)
        flattened = root / "target/flattened-pom.xml"
        if not flattened.is_file() or ET.parse(flattened).findtext("{*}version") != "0.1.0-SNAPSHOT":
            raise SystemExit("Expected the child POM to resolve its own revision")
        reports = root / "target/surefire-reports"
        results = list(reports.glob("TEST-*StandInGuardrailTest.xml"))
        if len(results) != 1:
            raise SystemExit("Expected the inherited G4 test to run")
        props = ET.parse(results[0]).find("properties")
        classpath = props.find("property[@name='java.class.path']").get("value")
        for jar in (f"qqq-backend-core-{core}.jar", f"qbit-guardrails-{parent}.jar"):
            if jar not in classpath:
                raise SystemExit(f"Expected {jar} on the test classpath")
        with source.open("a", encoding="utf-8") as handle:
            handle.write("// STAND-IN(core=QRun-IO/qqq#1)\n")
        negative = subprocess.run([*command, "-Dqbit.guardrails.skip=false"], cwd=root, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, errors="replace")
        if not negative.returncode or "malformed STAND-IN marker" not in negative.stdout:
            print(negative.stdout)
            raise SystemExit("Expected inherited enforcement to reject a malformed marker")
        source.write_text(source.read_text(encoding="utf-8").replace("SPDX-License-Identifier", "Missing-License"),
                          encoding="utf-8")
        style = subprocess.run([args.maven, "-B", "-ntp", *options, "validate"], cwd=root,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        if not style.returncode or "RegexpHeader" not in style.stdout:
            print(style.stdout)
            raise SystemExit("Expected inherited Checkstyle to reject a missing SPDX header")
        print(f"PASS: parent {parent}, Core {core}, guardrails and Checkstyle enforced")


if __name__ == "__main__":
    main()
