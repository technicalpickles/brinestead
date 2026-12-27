// The lock's tests, moved from sb with the script. `node --test .github/owner-approved/owner-approved.test.mjs`,
// with no dependencies, on the same node the workflow runs the script with.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, it } from 'node:test';
import { run } from './owner-approved.mjs';

const OWNER = 'josh';
const BOT = 'agent[bot]';
const HEAD = 'a'.repeat(40);
const OLDER = 'b'.repeat(40);

const at = (minute) => `2026-01-01T00:${String(minute).padStart(2, '0')}:00Z`;
const autoMerge = (login, minute = 10) => ({ enabledAt: at(minute), enabledBy: { login } });
const review = (state, oid = HEAD, minute = 10) => ({
  nodes: [{ state, submittedAt: at(minute), commit: { oid } }],
});
const resetAt = (minute) => ({ nodes: [{ createdAt: at(minute) }] });

/** An open pull request from OWNER into main, waiting for nothing but consent. */
const pull = (overrides = {}) => ({
  number: 1,
  author: { login: OWNER },
  baseRefName: 'main',
  headRefName: 'feature',
  headRefOid: HEAD,
  isCrossRepository: false,
  autoMergeRequest: null,
  reviews: { nodes: [] },
  timelineItems: { nodes: [] },
  ...overrides,
});

/** Answers like GitHub does, and keeps the last status posted for each commit. */
function github(pulls, pushes = [{ actor: OWNER, after: HEAD }]) {
  const statuses = {};
  const api = async (method, path, body) => {
    const url = new URL(path, 'https://api.github.com');
    if (method === 'POST' && url.pathname === '/graphql') {
      return { data: { repository: { defaultBranchRef: { name: 'main' }, pullRequests: { nodes: pulls } } } };
    }
    if (method === 'GET' && url.pathname === '/repos/josh/repo/activity') {
      return pushes
        .map(({ ref = 'feature', actor, after }) => ({ ref: `refs/heads/${ref}`, actor: { login: actor }, after }))
        .filter((p) => p.ref === url.searchParams.get('ref') && p.actor.login === url.searchParams.get('actor'));
    }
    if (method === 'POST' && url.pathname.startsWith('/repos/josh/repo/statuses/')) {
      statuses[url.pathname.split('/').pop()] = body;
      return {};
    }
    throw new Error(`unexpected ${method} ${path}`);
  };
  return { api, statuses };
}

async function statusOf(pulls, pushes, sha = HEAD) {
  const { api, statuses } = github(pulls, pushes);
  await run({ api, repo: 'josh/repo', sha, retryMs: 0 });
  assert.equal(statuses[sha].context, 'owner-approved');
  return statuses[sha];
}

const byBot = [{ actor: BOT, after: HEAD }];

describe('owner-approved: the owner’s own pull request', () => {
  it('passes once the owner turns on auto-merge', async () => {
    assert.equal((await statusOf([pull()])).state, 'pending');
    assert.equal((await statusOf([pull({ autoMergeRequest: autoMerge(OWNER) })])).state, 'success');
  });

  it('waits when someone else turned on auto-merge', async () => {
    assert.equal((await statusOf([pull({ autoMergeRequest: autoMerge(BOT) })])).state, 'pending');
  });

  it('waits when someone else pushed the head, even with the owner’s auto-merge on', async () => {
    const status = await statusOf([pull({ autoMergeRequest: autoMerge(OWNER) })], byBot);
    assert.equal(status.state, 'pending');
    assert.match(status.description, /Someone else pushed/);
  });

  it('waits after someone else force-pushes over the owner’s commit', async () => {
    const pushes = [
      { actor: BOT, after: HEAD },
      { actor: OWNER, after: OLDER },
    ];
    assert.equal((await statusOf([pull({ autoMergeRequest: autoMerge(OWNER) })], pushes)).state, 'pending');
  });

  it('passes again when the owner pushes on top', async () => {
    const pushes = [
      { actor: OWNER, after: HEAD },
      { actor: BOT, after: OLDER },
    ];
    assert.equal((await statusOf([pull({ autoMergeRequest: autoMerge(OWNER) })], pushes)).state, 'success');
  });

  it('doesn’t count the owner pushing the same commit to another branch', async () => {
    const pushes = [
      { actor: BOT, after: HEAD },
      { ref: 'other', actor: OWNER, after: HEAD },
    ];
    assert.equal((await statusOf([pull({ autoMergeRequest: autoMerge(OWNER) })], pushes)).state, 'pending');
  });

  it('treats a release-please pull request, which is pushed with the owner’s token, the same way', async () => {
    const release = { headRefName: 'release-please--branches--main--components--sb' };
    const pushes = [{ ref: release.headRefName, actor: OWNER, after: HEAD }];
    assert.equal((await statusOf([pull(release)], pushes)).state, 'pending');
    assert.equal((await statusOf([pull({ ...release, autoMergeRequest: autoMerge(OWNER) })], pushes)).state, 'success');
  });
});

describe('owner-approved: someone else’s pull request', () => {
  const theirs = (overrides = {}) => pull({ author: { login: BOT }, ...overrides });

  it('waits for the owner to approve', async () => {
    assert.equal((await statusOf([theirs()], byBot)).state, 'pending');
    assert.equal((await statusOf([theirs({ autoMergeRequest: autoMerge(BOT) })], byBot)).state, 'pending');
    assert.equal((await statusOf([theirs({ reviews: review('APPROVED') })], byBot)).state, 'success');
  });

  it('needs the approval even when the owner pushed the head and turned on auto-merge', async () => {
    assert.equal((await statusOf([theirs({ autoMergeRequest: autoMerge(OWNER) })])).state, 'pending');
  });

  it('waits again when a push lands after the approval', async () => {
    assert.equal((await statusOf([theirs({ reviews: review('APPROVED', OLDER) })], byBot)).state, 'pending');
  });

  for (const state of ['CHANGES_REQUESTED', 'DISMISSED']) {
    it(`waits when the owner’s last review is ${state}`, async () => {
      assert.equal((await statusOf([theirs({ reviews: review(state) })], byBot)).state, 'pending');
    });
  }

  it('passes an approved pull request from a fork, and no other', async () => {
    const fork = { author: { login: 'stranger' }, isCrossRepository: true };
    assert.equal((await statusOf([pull(fork)], [])).state, 'pending');
    assert.equal((await statusOf([pull({ ...fork, reviews: review('APPROVED') })], [])).state, 'success');
  });

  it('waits when the author’s account is gone', async () => {
    assert.equal((await statusOf([pull({ author: null, autoMergeRequest: autoMerge(OWNER) })])).state, 'pending');
  });
});

describe('owner-approved: a changed base or a reopen', () => {
  const consents = [
    ['auto-merge', { autoMergeRequest: autoMerge(OWNER, 10) }],
    ['approval', { author: { login: BOT }, reviews: review('APPROVED', HEAD, 10) }],
  ];

  for (const [name, consent] of consents) {
    it(`never passes into another branch (${name})`, async () => {
      assert.equal((await statusOf([pull({ ...consent, baseRefName: 'stack' })])).state, 'pending');
    });

    it(`drops consent given before it (${name})`, async () => {
      assert.equal((await statusOf([pull({ ...consent, timelineItems: resetAt(11) })])).state, 'pending');
      assert.equal((await statusOf([pull({ ...consent, timelineItems: resetAt(10) })])).state, 'pending');
      assert.equal((await statusOf([pull({ ...consent, timelineItems: resetAt(9) })])).state, 'success');
    });
  }
});

describe('owner-approved: the commit', () => {
  it('waits when no open pull request has it, such as after a close', async () => {
    assert.equal((await statusOf([])).state, 'pending');
    assert.equal((await statusOf([pull({ autoMergeRequest: autoMerge(OWNER) })], undefined, OLDER)).state, 'pending');
  });

  it('passes when any pull request with it passes, whatever the order', async () => {
    const yes = pull({ autoMergeRequest: autoMerge(OWNER) });
    const no = pull({ number: 2, author: { login: BOT } });
    assert.equal((await statusOf([yes, no])).state, 'success');
    assert.equal((await statusOf([no, yes])).state, 'success');
  });

  it('replaces an earlier success when GitHub can’t be asked', async () => {
    const { api, statuses } = github([]);
    const broken = async (method, path, body) => {
      if (path === '/graphql') return { errors: [{ message: 'down' }] };
      return api(method, path, body);
    };
    await assert.rejects(run({ api: broken, repo: 'josh/repo', sha: HEAD }), /down/);
    assert.equal(statuses[HEAD].state, 'pending');
  });

  it('refuses anything that isn’t a full commit id', async () => {
    const { api } = github([]);
    await assert.rejects(run({ api, repo: 'josh/repo', sha: '../../x' }), /Not a commit/);
  });
});

const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');
const SHARED = '.github/workflows/owner-approved-shared.yml';
const CALLER = '.github/owner-approved/caller/owner-approved.yml';
const TRIGGER = '.github/owner-approved/caller/owner-approved-trigger.yml';

/** The `run: |` blocks of a workflow, in order, as bash would get them. */
function runBlocks(path) {
  const lines = read(path).split('\n');
  return lines.flatMap((line, start) => {
    const key = line.match(/^(\s*)run: \|$/);
    if (!key) return [];
    const rest = lines.slice(start + 1);
    const end = rest.findIndex((l) => l.trim() && l.search(/\S/) <= key[1].length);
    const block = rest.slice(0, end === -1 ? rest.length : end);
    const indent = block[0].search(/\S/);
    return [block.map((l) => l.slice(indent)).join('\n')];
  });
}

/** Runs a step the way the runner does (`bash -e`), with `gh` and `node` replaced by recorders. */
function step(script, env, { ghExit = 0 } = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'owner-approved-'));
  try {
    const calls = join(dir, 'calls');
    writeFileSync(calls, '');
    for (const [name, exit] of [['gh', ghExit], ['node', 0]]) {
      writeFileSync(join(dir, name), `#!/bin/sh\necho "${name} $*" >>'${calls}'\nexit ${exit}\n`);
      chmodSync(join(dir, name), 0o755);
    }
    const { status } = spawnSync('bash', ['-e', '-c', script], {
      env: { PATH: `${dir}:/usr/bin:/bin`, RUNNER_TEMP: dir, ...env },
    });
    return { status, calls: readFileSync(calls, 'utf8').split('\n').filter(Boolean) };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

describe('owner-approved: the shared workflow', () => {
  const [decideStep, fallbackStep, ...others] = runBlocks(SHARED);
  const pinned = {
    SCRIPT_REPO: 'josh/brinestead',
    SCRIPT_SHA: OLDER,
    SCRIPT_REF: `josh/brinestead/${SHARED}@${OLDER}`,
    GITHUB_REPOSITORY: 'josh/repo',
    HEAD_SHA: HEAD,
  };

  it('has the two steps these tests run', () => {
    assert.ok(decideStep && fallbackStep);
    assert.equal(others.length, 0);
  });

  it('runs the script from the pinned commit of its own repository, not the caller’s', () => {
    const { status, calls } = step(decideStep, pinned);
    assert.equal(status, 0);
    assert.equal(calls.length, 2);
    assert.ok(calls[0].startsWith(`gh api repos/josh/brinestead/contents/.github/owner-approved/owner-approved.mjs?ref=${OLDER} `), calls[0]);
    assert.match(calls[1], /^node .*\/owner-approved\.mjs$/);
  });

  for (const [name, env] of [
    ['a branch', { SCRIPT_REF: `josh/brinestead/${SHARED}@refs/heads/main` }],
    ['a short commit', { SCRIPT_REF: `josh/brinestead/${SHARED}@${OLDER.slice(0, 7)}` }],
    ['nothing from GitHub about the commit', { SCRIPT_SHA: '', SCRIPT_REF: '' }],
  ]) {
    it(`fetches and runs nothing when the caller’s pin is ${name}`, () => {
      const { status, calls } = step(decideStep, { ...pinned, ...env });
      assert.equal(status, 1);
      assert.deepEqual(calls, []);
    });
  }

  it('fails without running anything when the script can’t be fetched', () => {
    const { status, calls } = step(decideStep, pinned, { ghExit: 1 });
    assert.equal(status, 1);
    assert.deepEqual(calls.filter((call) => call.startsWith('node ')), []);
  });

  it('then takes back any earlier success on the caller’s commit', () => {
    assert.match(read(SHARED), /if: failure\(\) \|\| cancelled\(\)\n\s+run: \|/);
    const { status, calls } = step(fallbackStep, pinned);
    assert.equal(status, 0);
    assert.equal(calls.length, 1);
    assert.ok(calls[0].startsWith(`gh api -X POST repos/josh/repo/statuses/${HEAD} -f context=owner-approved -f state=pending `), calls[0]);
  });
});

describe('owner-approved: the repository around it', () => {
  const permissions = (path) => read(path).match(/^permissions:.*(?:\n {2}.*)*/m)[0].replace('permissions:', '').trim().split(/\n\s*/);

  it('has no workflow job that would post a check named owner-approved', () => {
    const workflows = readdirSync(new URL('../workflows', import.meta.url)).map((file) => `.github/workflows/${file}`);
    for (const path of [...workflows, CALLER, TRIGGER]) {
      assert.doesNotMatch(read(path), /^\s+(owner-approved:|(- )?name:\s*['"]?owner-approved['"]?\s*$)/m, path);
    }
  });

  it('gives a caller the permissions the shared workflow asks for, and no more', () => {
    const wanted = ['contents: read', 'pull-requests: read', 'statuses: write'];
    assert.deepEqual(permissions(SHARED), wanted);
    assert.deepEqual(permissions(CALLER), wanted);
  });

  it('gives the trigger, which a pull request can change, no permissions', () => {
    assert.deepEqual(permissions(TRIGGER), ['{}']);
  });
});
