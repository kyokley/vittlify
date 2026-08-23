{ pkgs, config, lib, ... }:

{
  # https://devenv.sh/basics/
  env = rec {
    GREET = "Vittlify";

    SOCKET = "/tmp/vittlify-pgdump-socket";
    DOCKER_LOCALHOST = "localhost";

    REMOTE_SSH_SERVER = lib.mkDefault ""; # Override this in devenv.local.nix
    PGPASS_PATH = lib.mkDefault "";

    DEFAULT_DOCKER_COMPOSE_ARGS = "-f docker-compose.yml";
    PROD_DOCKER_COMPOSE_ARGS = "${DEFAULT_DOCKER_COMPOSE_ARGS} -f compose/docker-compose.prod.yml";
    DEV_DOCKER_COMPOSE_ARGS = "${DEFAULT_DOCKER_COMPOSE_ARGS} -f compose/docker-compose.dev.yml";
  };

  # https://devenv.sh/packages/
  packages = [pkgs.docker];

  # https://devenv.sh/languages/
  languages.python = {
    enable = true;
    version = "3.10";
    uv = {
      enable = true;
    };
  };

  # https://devenv.sh/processes/
  # processes.dev.exec = "${lib.getExe pkgs.watchexec} -n -- ls -la";

  # https://devenv.sh/services/
  # services.postgres.enable = true;

  # https://devenv.sh/scripts/
  scripts = {
    hello.exec = ''
      echo Welcome to
      echo $GREET | ${pkgs.figlet}/bin/figlet -f slant | ${pkgs.lolcat}/bin/lolcat
    '';
    _docker_base.exec = ''
      docker compose ${config.env.DEV_DOCKER_COMPOSE_ARGS} "$@"
    '';
    up.exec = ''
      _docker_base up "$@"
    '';
    down.exec = ''
      _docker_base down "$@"
    '';
    _docker_exec.exec = ''
      _docker_base exec "$@"
    '';
    shell.exec = ''
      _docker_exec "$@" /bin/bash
    '';
    build.exec = ''
      _docker_base build
    '';
    fresh.exec = ''
      set -x
      down -v
      up -d
      sleep 3
      _docker_exec vittlify /bin/bash -c 'python manage.py migrate'
      _docker_exec vittlify /bin/bash -c 'python manage.py seed_data'
    '';
    attach.exec = ''
      _docker_base attach "$@"
    '';
    _docker_run.exec = ''
      _docker_base run vittlify /bin/bash -c "$@"
    '';
    tests.exec = ''
      _docker_run 'python manage.py test'
    '';
    check-migrations.exec = ''
      _docker_run 'python manage.py makemigrations --check --dry-run'
    '';
    createdb.exec = ''
      _docker_exec postgres createdb -U postgres postgres
    '';
    dropdb.exec = ''
      _docker_exec postgres dropdb -U postgres postgres || true
    '';
    db-reload.exec = ''
      set -x

      dropdb
      createdb

      ssh -q -M -S ${config.env.SOCKET} -fnNT -L 5632:localhost:5632 ${config.env.REMOTE_SSH_SERVER} 2>&1 >/dev/null

      docker run \
        --rm -i \
        --net=host \
        -e "PGTZ=America/Chicago" \
        -v "${config.env.PGPASS_PATH}:/root/.pgpass" \
        --entrypoint "pg_dump" \
        kyokley/psql \
        -U postgres -h ${config.env.DOCKER_LOCALHOST} -p 5632 -d postgres | docker run \
        --rm -i \
        --net=host \
        -v "${config.env.PGPASS_PATH}:/root/.pgpass" \
        kyokley/psql \
        -U postgres -h ${config.env.DOCKER_LOCALHOST} -p 5633 postgres
      ssh -q -S ${config.env.SOCKET} -O exit ${config.env.REMOTE_SSH_SERVER} 2>&1 >/dev/null
    '';
  };

  # https://devenv.sh/basics/
  enterShell = ''
    hello
  '';

  # https://devenv.sh/tasks/
  # tasks = {
  #   "myproj:setup".exec = "mytool build";
  #   "devenv:enterShell".after = [ "myproj:setup" ];
  # };

  # https://devenv.sh/tests/
  enterTest = ''
    echo "Running tests"
  '';

  # https://devenv.sh/git-hooks/
  # git-hooks.hooks.shellcheck.enable = true;

  # See full reference at https://devenv.sh/reference/options/
}
