import { execFile } from 'node:child_process';
import { existsSync, readdirSync, realpathSync } from 'node:fs';
import { delimiter, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { homedir } from 'node:os';

export class PythonVersionError extends Error {
  readonly version: string;
  constructor(version: string) {
    super(
      `Python ${version} is too old. Install Python 3.11 or newer or set lemma.pythonPath.`,
    );
    this.version = version;
  }
}

export function workspaceTrustError(trusted: boolean): string | undefined {
  return trusted
    ? undefined
    : 'Trust this workspace before running Lemma programs.';
}

/** Probe only Python itself, without requiring third-party packages. */
export function probePython(python: string): Promise<{ python: string }> {
  return new Promise((resolveProbe, reject) => {
    execFile(
      python,
      ['-I', '-c', 'import sys; print(sys.version.split()[0])'],
      { timeout: 10000, maxBuffer: 65536, windowsHide: true },
      (error, stdout) => {
        if (error)
          return reject(
            new Error('Could not run the selected file as Python.'),
          );
        const version = stdout.trim();
        const match = /^(\d+)\.(\d+)\.\d+/.exec(version);
        if (!match)
          return reject(
            new Error('The selected Python returned an invalid version.'),
          );
        if (
          Number(match[1]) < 3 ||
          (Number(match[1]) === 3 && Number(match[2]) < 11)
        )
          return reject(new PythonVersionError(version));
        resolveProbe({ python: version });
      },
    );
  });
}

function within(child: string, parent: string): boolean {
  const rel = relative(resolve(parent), resolve(child));
  return (
    rel === '' ||
    (!rel.startsWith(`..${sep}`) && rel !== '..' && !isAbsolute(rel))
  );
}

function children(directory: string): string[] {
  try {
    return readdirSync(directory)
      .sort()
      .reverse()
      .map((entry) => join(directory, entry));
  } catch {
    return [];
  }
}

/** Candidate order is PATH python3, PATH python, then known macOS installs. */
export function pythonCandidates(
  pathValue: string,
  home: string,
  platform: NodeJS.Platform,
): string[] {
  const dirs = pathValue.split(delimiter).filter((value) => isAbsolute(value));
  const names =
    platform === 'win32'
      ? ['python3.exe', 'python.exe']
      : ['python3', 'python'];
  const found = names.flatMap((name) =>
    dirs.map((directory) => join(directory, name)),
  );
  if (platform === 'darwin') {
    found.push('/opt/homebrew/bin/python3', '/usr/local/bin/python3');
    found.push(
      ...children(join(home, '.pyenv/versions')).map((directory) =>
        join(directory, 'bin/python'),
      ),
    );
    found.push(
      ...children(join(home, '.local/share/uv/python')).map((directory) =>
        join(directory, 'bin/python3'),
      ),
    );
  }
  return [...new Set(found)];
}

/** Never execute an interpreter inside a workspace unless configured explicitly. */
export async function discoverPython(
  configured: string,
  workspaces: string[],
  pathValue = process.env.PATH ?? '',
  home = homedir(),
  platform: NodeJS.Platform = process.platform,
): Promise<string> {
  if (configured) {
    try {
      await probePython(configured);
      return configured;
    } catch (error) {
      if (error instanceof PythonVersionError) throw error;
      throw new Error(
        `Cannot run configured Python at ${configured}. Check lemma.pythonPath.`,
      );
    }
  }
  let older: PythonVersionError | undefined;
  for (const candidate of pythonCandidates(pathValue, home, platform)) {
    if (!existsSync(candidate)) continue;
    try {
      const real = realpathSync(candidate);
      if (
        workspaces.some(
          (workspace) =>
            within(candidate, workspace) ||
            within(real, workspace) ||
            (existsSync(workspace) && within(real, realpathSync(workspace))),
        )
      )
        continue;
      await probePython(candidate);
      return candidate;
    } catch (error) {
      if (error instanceof PythonVersionError && !older) older = error;
    }
  }
  if (older) throw older;
  throw new Error(
    'No Python found. Install Python 3.11 or newer or set lemma.pythonPath.',
  );
}
