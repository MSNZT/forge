"""Contracts for the Compose model and the containers it actually started."""

import json
import shlex


def model(services, profile="", prefix=""):
    """Match fields on their own service, independent of YAML/JSON formatting."""
    cli = prefix + "docker compose -f /lab/compose.yaml"
    if profile:
        cli += " --profile " + profile
    expected = shlex.quote(json.dumps(services, separators=(",", ":")))
    return f"""model=$({cli} config --format json)
jq -e --argjson expected {expected} '
  .services as $actual |
  if ($actual | keys) != ($expected | keys) then
    error("Сервисы проекта. Ожидались " + ($expected | keys | join(", ")) +
          ". Получены " + ($actual | keys | join(", ")))
  else
    all($expected | keys[]; . as $name |
      $expected[$name] as $wanted |
      $actual[$name] as $service |
      all($wanted | to_entries[]; . as $field |
        if $field.key == "environment" then
          all($field.value | to_entries[]; . as $pair |
            if $service.environment[$pair.key] == $pair.value then true
            else error($name + ".environment." + $pair.key + " должно быть " + ($pair.value | tojson)) end)
        elif $service[$field.key] == $field.value then true
        else error($name + "." + $field.key + " должно быть " + ($field.value | tojson)) end))
  end
' <<<"$model" >/dev/null || {{
  echo 'Сверь итоговую модель через docker compose config --format json.'
  exit 1
}}
"""


def instances(name, seconds, count=1, status="running", profile="", extra="true"):
    options = " --profile " + profile if profile else ""
    return f"""ids=$(docker compose -f /lab/compose.yaml{options} ps -a -q {name})
if [[ -z "$ids" ]]; then echo 'Не найден контейнер сервиса {name}.'; exit 1; fi
docker inspect $ids | jq -e '
  length == {count} and all(.[];
    .State.Status == "{status}" and .Config.Image == "busybox:1.36" and
    .Path == "sleep" and .Args == ["{seconds}"] and ({extra}))
' >/dev/null || {{
  echo 'Сервис {name} должен выполнять sleep {seconds}. Ожидается контейнеров в состоянии {status} — {count}.'
  docker compose -f /lab/compose.yaml{options} ps -a
  exit 1
}}
"""


def sleeper(seconds, tag="1.36", **fields):
    return dict(image="busybox:" + tag, command=["sleep", str(seconds)], **fields)


BASE = "set -euo pipefail\ntest -s /lab/compose.yaml\n"


def project_check(slug):
    services = {"worker": sleeper(3600)}
    if slug == "env":
        services["worker"]["environment"] = {"ROLE": "queue"}
    if slug in ("second", "entry"):
        services["api"] = sleeper(3600)
    script = BASE + model(services)
    if slug == "config":
        return script + 'test "$(cat services.txt)" = worker'
    if slug == "down":
        return script + """containers=$(docker ps -aq --filter label=com.docker.compose.project=lab)
networks=$(docker network ls -q --filter label=com.docker.compose.project=lab)
test -z "$containers$networks"
docker image inspect busybox:1.36 >/dev/null"""
    if slug in ("stop", "exam"):
        return script + instances("worker", 3600, status="exited") + "docker image inspect busybox:1.36 >/dev/null"
    script += instances("worker", 3600, count=2 if slug == "scale" else 1)
    if "api" in services:
        script += instances("api", 3600)
    if slug == "exec":
        script += "docker compose ps -q worker | cmp - /tmp/worker-id\n"
        script += "docker compose exec -T worker cat /tmp/check | cmp - <(printf 'ok\\n')"
    if slug == "env":
        script += "docker compose exec -T worker env | grep -x ROLE=queue"
    return script


def profile_check(slug):
    api = sleeper(60)
    if slug in ("env", "entry"):
        api["environment"] = {"DEBUG": "false"}
    if slug == "entry":
        api["environment"]["MODE"] = "prod"
    if slug in ("readonly", "entry"):
        api["read_only"] = True
    script = BASE + model({"api": api}, prefix="env -u TAG " if slug == "verify" else "")
    if slug == "verify":
        for tag in ("", "1.35", "1.36.1"):
            script += model({"api": sleeper(60, tag or "1.36")}, prefix=f"TAG={tag} ")
    if slug in ("service", "exam"):
        profile, seconds = ("debug", 120) if slug == "service" else ("jobs", 90)
        script += model({"api": api, "worker": sleeper(seconds, profiles=[profile])}, profile)
        if slug == "service":
            script += instances("api", 60, profile=profile)
            script += instances("worker", seconds, profile=profile)
    if slug == "readonly":
        script += instances("api", 60, extra=".HostConfig.ReadonlyRootfs == true")
    if slug in ("entry", "verify"):
        script += """ids=$(docker ps -aq --filter label=com.docker.compose.project=lab)
if [[ -n "$ids" ]]; then echo 'Оставь только файл конфигурации, без контейнеров проекта.'; exit 1; fi"""
    return script
