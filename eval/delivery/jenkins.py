"""Loopback-only Jenkins lifecycle and real technical/failure jobs; never prints credentials."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import httpx

from eval.delivery.__main__ import run

RUNTIME = Path(".runtime/p4")
EVIDENCE = Path("docs/evidence/phase4/member2")
BASE = "http://127.0.0.1:18084"
JOBS = ("phase4-technical-success", "phase4-failure-guard")


def start() -> None:
    try:
        existing = json.loads(run(["docker", "inspect", "idea-p4-jenkins"]))[0]
    except RuntimeError:
        existing = None
    if existing is not None:
        if existing["Config"].get("Labels", {}).get("project") != "idea-phase4":
            raise ValueError("refusing to replace an unowned Jenkins container")
        target = json.loads(run(["docker", "image", "inspect", "idea-p4-jenkins:7132b8f"]))[0]["Id"]
        if existing["Image"] == target:
            if not existing["State"]["Running"]:
                run(["docker", "start", "idea-p4-jenkins"])
            print("Owned Jenkins container already uses the current image")
            return
        run(["docker", "stop", "--time", "20", "idea-p4-jenkins"])
        run(["docker", "rm", "idea-p4-jenkins"])  # retain the named home volume and credentials
    run(["docker", "volume", "create", "--label", "project=idea-phase4", "idea-p4-jenkins-home"])
    run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            "idea-p4-jenkins",
            "--label",
            "project=idea-phase4",
            "--network",
            "kind",
            "--memory",
            "1536m",
            "--cpus",
            "2",
            "--group-add",
            "0",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges:true",
            "-p",
            "127.0.0.1:18084:8080",
            "--env-file",
            str(RUNTIME / "jenkins.env"),
            "--env",
            "JAVA_OPTS=-Djenkins.install.runSetupWizard=false -Xmx768m",
            "-v",
            "idea-p4-jenkins-home:/var/jenkins_home",
            "--mount",
            "type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock",
            "--mount",
            f"type=bind,source={(RUNTIME / 'jenkins-kubeconfig.json').resolve()},target=/run/p4/kubeconfig.json,readonly",
            "idea-p4-jenkins:7132b8f",
        ]
    )
    print(
        "Started localhost-only non-root Jenkins with private namespace credential; trusted project jobs only"
    )


def job_xml() -> bytes:
    root = ET.Element("flow-definition", {"plugin": "workflow-job"})
    ET.SubElement(
        root, "description"
    ).text = "Phase4 isolated technical verification, not release acceptance"
    ET.SubElement(root, "keepDependencies").text = "false"
    properties = ET.SubElement(root, "properties")
    definitions = ET.SubElement(
        ET.SubElement(properties, "hudson.model.ParametersDefinitionProperty"),
        "parameterDefinitions",
    )
    for name, value in (("TECHNICAL_ONLY", "true"), ("INJECT_FAILURE", "false")):
        parameter = ET.SubElement(definitions, "hudson.model.BooleanParameterDefinition")
        ET.SubElement(parameter, "name").text = name
        ET.SubElement(parameter, "defaultValue").text = value
    for name, value in (
        ("REGISTRY", "localhost:5001/idea-p4"),
        ("QUALITY_DIR", ".runtime/p4/quality"),
        ("KUBE_CREDENTIAL_ID", "idea-p4-kubeconfig"),
        ("REGISTRY_CREDENTIAL_ID", "idea-p4-registry"),
    ):
        parameter = ET.SubElement(definitions, "hudson.model.StringParameterDefinition")
        ET.SubElement(parameter, "name").text = name
        ET.SubElement(parameter, "defaultValue").text = value
    definition = ET.SubElement(
        root,
        "definition",
        {
            "class": "org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition",
            "plugin": "workflow-cps",
        },
    )
    scm = ET.SubElement(definition, "scm", {"class": "hudson.plugins.git.GitSCM", "plugin": "git"})
    ET.SubElement(scm, "configVersion").text = "2"
    remote = ET.SubElement(
        ET.SubElement(scm, "userRemoteConfigs"), "hudson.plugins.git.UserRemoteConfig"
    )
    ET.SubElement(
        remote, "url"
    ).text = "https://github.com/i243086-dotcom/idea-generator-go-no-go.git"
    branch = ET.SubElement(ET.SubElement(scm, "branches"), "hudson.plugins.git.BranchSpec")
    ET.SubElement(branch, "name").text = "*/feat/p4-agenticops-devops"
    ET.SubElement(scm, "doGenerateSubmoduleConfigurations").text = "false"
    ET.SubElement(scm, "submoduleCfg", {"class": "empty-list"})
    ET.SubElement(scm, "extensions")
    ET.SubElement(definition, "scriptPath").text = "Jenkinsfile"
    ET.SubElement(definition, "lightweight").text = "true"
    ET.SubElement(root, "triggers")
    ET.SubElement(root, "disabled").text = "false"
    return str(ET.tostring(root, encoding="unicode")).encode("utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["start", "configure", "run", "status"])
    p.add_argument("--job", choices=JOBS)
    args = p.parse_args()
    if args.operation == "start":
        start()
        return
    auth = json.loads((RUNTIME / "jenkins-auth.json").read_text())
    with httpx.Client(
        base_url=BASE,
        auth=(auth["user"], auth["password"]),
        timeout=45,
        trust_env=False,
        follow_redirects=False,
    ) as client:
        crumb = client.get("/crumbIssuer/api/json")
        crumb.raise_for_status()
        client.headers[crumb.json()["crumbRequestField"]] = crumb.json()["crumb"]
        if args.operation == "configure":
            for name in JOBS:
                exists = client.get(f"/job/{name}/api/json").status_code == 200
                route = f"/job/{name}/config.xml" if exists else "/createItem?name=" + name
                response = client.post(
                    route, content=job_xml(), headers={"Content-Type": "application/xml"}
                )
                if response.status_code not in {200, 201, 302}:
                    response.raise_for_status()
                client.get(f"/job/{name}/api/json").raise_for_status()
            print(
                "Configured two real SCM Pipeline jobs; no release approval or human labels created"
            )
        elif args.operation == "run":
            for name in [args.job] if args.job else reversed(JOBS):
                route = f"/job/{name}/buildWithParameters"
                response = client.post(
                    route,
                    data={
                        "TECHNICAL_ONLY": "true",
                        "INJECT_FAILURE": "true" if name.endswith("guard") else "false",
                    },
                )
                response.raise_for_status()
                print("Queued", name, "at", response.headers.get("Location", "queue"))
        else:
            EVIDENCE.mkdir(parents=True, exist_ok=True)
            results: dict[str, Any] = {}
            for name in JOBS:
                response = client.get(
                    f"/job/{name}/api/json", params={"tree": "builds[number,result,building,url]"}
                )
                response.raise_for_status()
                results[name] = response.json()["builds"]
                for build in results[name][:2]:
                    if not build["building"]:
                        console = client.get(f"/job/{name}/{build['number']}/consoleText")
                        console.raise_for_status()
                        text = console.text.replace(auth["password"], "[REDACTED]")
                        (EVIDENCE / f"jenkins-{name}-{build['number']}.log").write_text(
                            text, encoding="utf-8"
                        )
                        try:
                            stages = client.get(
                                f"/job/{name}/{build['number']}/wfapi/describe", timeout=5
                            )
                            if stages.status_code == 200:
                                build["stages"] = stages.json().get("stages", [])
                        except httpx.TimeoutException:
                            build["stage_details"] = (
                                "unavailable: stage API timeout; core result retained"
                            )
            (EVIDENCE / "jenkins-results.json").write_text(
                json.dumps(results, indent=2), encoding="utf-8"
            )
            print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
