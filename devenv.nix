{ pkgs, lib, config, inputs, ... }:

{
  # https://devenv.sh/basics/
  env = rec {
    GREET = "Vittlify";

    DEFAULT_DOCKER_COMPOSE_ARGS = "-f docker-compose.yml";
    PROD_DOCKER_COMPOSE_ARGS = "${DEFAULT_DOCKER_COMPOSE_ARGS} -f compose/docker-compose.prod.yml";
    DEV_DOCKER_COMPOSE_ARGS = "${DEFAULT_DOCKER_COMPOSE_ARGS} -f compose/docker-compose.dev.yml";
  };

  # https://devenv.sh/packages/
  packages = [pkgs.docker];

  # https://devenv.sh/languages/
  languages.python = {
    enable = true;
    version = "3.14";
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
      _docker_run 'python manage.py makemigrations --check'
    '';
    createdb.exec = ''
      _docker_exec postgres createdb -U postgres postgres
    '';
    dropdb.exec = ''
      _docker_exec postgres dropdb -U postgres postgres || true
    '';
    db-reload.exec = ''
      dropdb
      createdb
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
