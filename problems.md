✓ curl       8.18.0
  ! ollama     not found — optional, needed to answer
  ✓ disk       234 GB free
  · ram        15.4 GB
  · gpu        NVIDIA RTX 2000 Ada Generation Laptop GPU, 8188 MiB
  ✓ port 8000  free
  ✓ port 5173  free

Installing what's missing

  pnpm: not enabled
    $ corepack enable pnpm
    Install pnpm? [y/N] y
Internal Error: EACCES: permission denied, symlink '../share/nodejs/corepack/dist/pnpm.js' -> '/usr/bin/pnpm'
    at async Object.symlink (node:internal/fs/promises:998:10)
    at async EnableCommand.generatePosixLink (/usr/share/nodejs/corepack/dist/lib/corepack.cjs:42808:5)
    at async EnableCommand.execute (/usr/share/nodejs/corepack/dist/lib/corepack.cjs:42792:11)
    at async EnableCommand.validateAndExecute (/usr/share/nodejs/corepack/dist/lib/corepack.cjs:40475:22)
    at async _Cli.run (/usr/share/nodejs/corepack/dist/lib/corepack.cjs:41509:18)
    at async Object.runMain (/usr/share/nodejs/corepack/dist/lib/corepack.cjs:43478:12)
  ✗ pnpm: the install failed — run the command above yourself to see why

  ollama: not found — optional, needed to answer
    $ curl -fsSL https://ollama.com/install.sh | sh
    (asks for your password: it installs system-wide)
    Install ollama? [y/N]

Your installation is mostly fine. The problem is a Linux permission issue when Corepack tries to create the pnpm symlink inside /usr/bin/.

Since you're using WSL Ubuntu, here's how to fix it properly.

1. Fix pnpm installation
Your error:


text
EACCES: permission denied, symlink '../share/nodejs/corepack/dist/pnpm.js' -> '/usr/bin/pnpm'
Corepack doesn't have permission to write to /usr/bin.

Run:


bash
sudo corepack enable pnpm
Then activate pnpm:


bash
corepack prepare pnpm@latest --activate
Verify:


bash
pnpm --version
Expected: pnpm version displayed
If corepack prepare isn't supported by your installed Corepack version, use:


bash
sudo npm install -g pnpm
Don't run both installation methods unnecessarily.

2. Install Ollama (optional)
Your system has an NVIDIA RTX 2000 Ada GPU with 8 GB VRAM, so Ollama is worth trying for local AI models.

Install:


bash
curl -fsSL https://ollama.com/install.sh | sh
Check:


bash
ollama --version
Start the Ollama service:


bash
sudo service ollama start
Check whether NVIDIA GPU support is available:


bash
nvidia-smi
Then download a relatively small model:


bash
ollama pull qwen2.5:3b
Run it:


bash
ollama run qwen2.5:3b
3. Verify everything
Run:


bash
node --version
npm --version
pnpm --version
ollama --version
nvidia-smi
4. Important WSL recommendation
For your WSL development environment, I recommend keeping these tools installed:

Tool

Purpose

Git

Version control

Node.js

JavaScript runtime

npm

Package manager

pnpm

Fast package manager

Ollama

Local AI models

Python

AI and automation

Docker

Containers

NVIDIA CUDA support

GPU computing

One important note: WSL GPU support depends on your Windows NVIDIA driver and WSL configuration. You generally should not install a separate Linux NVIDIA display driver inside WSL.

My recommendation
Fix pnpm first, then install Ollama if your project actually needs local AI inference.

Once pnpm is fixed, send me the output of:


bash
pnpm --version
ollama --version
nvidia-smi
I can help you verify that your WSL environment is correctly configured for GPU-accelerated development.


Log in for personalized, step-by-step guidance.


Log in

Sign up for free
kwanghooi@PRECISION_YEW:~/projects/Daedalus$ sudo corepack enable pnpm
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ corepack prepare pnpm@latest --activate
Preparing pnpm@latest for immediate activation...
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ pnpm --version
node:internal/modules/cjs/loader:1386
  throw err;
  ^

Error: Cannot find module '/home/yewkwanghooi/.cache/node/corepack/pnpm/12.29.0/bin/pnpm.cjs'
    at Module._resolveFilename (node:internal/modules/cjs/loader:1383:15)
    at defaultResolveImpl (node:internal/modules/cjs/loader:1025:19)
    at resolveForCJSWithHooks (node:internal/modules/cjs/loader:1030:22)
    at Module._load (node:internal/modules/cjs/loader:1192:37)
    at TracingChannel.traceSync (node:diagnostics_channel:328:14)
    at wrapModuleLoad (node:internal/modules/cjs/loader:237:24)
    at executeUserEntryPoint (node:internal/modules/run_main:171:5)
    at process.processTicksAndRejections (node:internal/process/task_queues:88:21) {
  code: 'MODULE_NOT_FOUND',
  requireStack: []
}

Node.js v22.22.1

Your Corepack installation appears to have a broken pnpm cache or an incomplete pnpm download. Node.js itself is working (v22.22.1).

Let's fix this cleanly. I recommend using Corepack first, without mixing it with another global pnpm installation.

Step 1. Remove the broken Corepack cache
Run:


bash
rm -rf ~/.cache/node/corepack
This removes cached package-manager files, not your projects.

Step 2. Check Corepack configuration

bash
corepack --version
which node
which corepack
which pnpm
Step 3. Prepare pnpm again

bash
corepack cache clean
corepack prepare pnpm@latest --activate
If corepack cache clean isn't supported, that's okay; continue with the second command.

Step 4. Test pnpm

bash
pnpm --version
If it still fails, use the alternative installation below.

Alternative: Install pnpm directly using npm
This avoids Corepack entirely:


bash
sudo npm uninstall -g pnpm
sudo npm install -g pnpm@latest
Check:


bash
pnpm --version
Step 5. Verify your Node environment
Run:


bash
node -v
npm -v
pnpm -v
One recommendation for your WSL setup
You're running Node.js 22.22.1. For a development environment, I'd recommend eventually managing Node versions using NVM rather than relying on Ubuntu's system-wide Node installation.

This makes it easier to switch Node versions between projects.

Before we change anything else, run these commands and send me the output:


bash
which node
which npm
which corepack
which pnpm
corepack --version
I want to check whether your Node.js and Corepack installations are coming from the same location so we don't create more package-manager conflicts.


yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ sudo corepack enable pnpm
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ corepack prepare pnpm@latest --activate
Preparing pnpm@latest for immediate activation...
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ pnpm --version
node:internal/modules/cjs/loader:1386
  throw err;
  ^

Error: Cannot find module '/home/yewkwanghooi/.cache/node/corepack/pnpm/12.29.0/bin/pnpm.cjs'
    at Module._resolveFilename (node:internal/modules/cjs/loader:1383:15)
    at defaultResolveImpl (node:internal/modules/cjs/loader:1025:19)
    at resolveForCJSWithHooks (node:internal/modules/cjs/loader:1030:22)
    at Module._load (node:internal/modules/cjs/loader:1192:37)
    at TracingChannel.traceSync (node:diagnostics_channel:328:14)
    at wrapModuleLoad (node:internal/modules/cjs/loader:237:24)
    at executeUserEntryPoint (node:internal/modules/run_main:171:5)
    at process.processTicksAndRejections (node:internal/process/task_queues:88:21) {
  code: 'MODULE_NOT_FOUND',
  requireStack: []
}

Node.js v22.22.1
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ rm -rf ~/.cache/node/corepack
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ corepack --version
which node
which corepack
which pnpm
0.24.0
/usr/bin/node
/usr/bin/corepack
/usr/bin/pnpm
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ corepack cache clean
corepack prepare pnpm@latest --activate
Unknown Syntax Error: Command not found; did you mean one of:

  0. corepack -h
  1. corepack -v
  2. corepack disable [--install-directory #0] ...
  3. corepack enable [--install-directory #0] ...
  4. corepack install <-g,--global> [--all] [--cache-only] ...
  5. corepack install
  6. corepack pack [--all] [--json] [-o,--output #0] ...
  7. corepack up
  8. corepack use <pattern>
  9. corepack hydrate [--activate] <fileName>
 10. corepack prepare [--activate] [--all] [--json] [-o,--output] ...

While running cache clean
Preparing pnpm@latest for immediate activation...
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ pnpm --version
node:internal/modules/cjs/loader:1386
  throw err;
  ^

Error: Cannot find module '/home/yewkwanghooi/.cache/node/corepack/pnpm/12.29.0/bin/pnpm.cjs'
    at Module._resolveFilename (node:internal/modules/cjs/loader:1383:15)
    at defaultResolveImpl (node:internal/modules/cjs/loader:1025:19)
    at resolveForCJSWithHooks (node:internal/modules/cjs/loader:1030:22)
    at Module._load (node:internal/modules/cjs/loader:1192:37)
    at TracingChannel.traceSync (node:diagnostics_channel:328:14)
    at wrapModuleLoad (node:internal/modules/cjs/loader:237:24)
    at executeUserEntryPoint (node:internal/modules/run_main:171:5)
    at process.processTicksAndRejections (node:internal/process/task_queues:88:21) {
  code: 'MODULE_NOT_FOUND',
  requireStack: []
}

Node.js v22.22.1
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$

Thanks, now I can see the problem more clearly.

You're using:

Node.js: /usr/bin/node

Corepack: /usr/bin/corepack

pnpm: /usr/bin/pnpm

Corepack version: 0.24.0

Your /usr/bin/pnpm launcher is pointing to a Corepack-managed package that isn't being installed correctly.

My recommendation: stop using Corepack for pnpm and install pnpm directly through npm. This is the simplest fix for your current setup.

Step 1. Disable the broken Corepack pnpm launcher

bash
sudo corepack disable pnpm
Step 2. Remove the broken pnpm symlink

bash
sudo rm -f /usr/bin/pnpm
sudo rm -f /usr/bin/pnpx
This removes the launchers, not your projects.

Step 3. Install pnpm directly

bash
sudo npm install -g pnpm@latest
Step 4. Verify installation

bash
which pnpm
pnpm --version
You should now see a working pnpm version.

Step 5. Check your development environment
Run:


bash
node -v
npm -v
pnpm -v
git --version
Why this happened
Your Corepack installation (0.24.0) is relatively old, and its pnpm launcher is trying to load:


text
~/.cache/node/corepack/pnpm/12.29.0/bin/pnpm.cjs
But that file is missing.

Installing pnpm directly avoids this Corepack cache/launcher problem.

One more thing: I noticed you're working inside:


text
~/projects/Daedalus
I recommend getting your Node.js, npm, pnpm and Ollama environment stable before installing more development tools.

Run the five steps above and send me the output of:


bash
which pnpm
pnpm --version
npm list -g --depth=0
We'll make sure your WSL development environment is clean and reliable.


i@PRECISION_YEW:~/projects/Daedalus$ sudo corepack disable pnpm
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ sudo rm -f /usr/bin/pnpm
sudo rm -f /usr/bin/pnpx
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ sudo npm install -g pnpm@latest

added 3 packages in 3s
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ which pnpm
pnpm --version
/usr/local/bin/pnpm
-bash: /usr/bin/pnpm: No such file or directory
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ node -v
npm -v
pnpm -v
git --version
v22.22.1
9.2.0
-bash: /usr/bin/pnpm: No such file or directory
git version 2.53.0
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$

Good news! pnpm installed successfully. Your problem now is very small: Bash is remembering the old /usr/bin/pnpm location even though you've installed pnpm at /usr/local/bin/pnpm.

This is called Bash command hashing.

Step 1. Clear Bash's command cache
Run:


bash
hash -r
Step 2. Verify pnpm

bash
which pnpm
pnpm --version
Expected:


text
/usr/local/bin/pnpm
<your pnpm version>
Step 3. Verify all development tools

bash
node -v
npm -v
pnpm -v
git --version
Step 4. Check pnpm installation

bash
pnpm doctor
If supported by your pnpm version, this checks your installation environment.

Installation completed
Step 5. Test inside your Daedalus project

bash
cd ~/projects/Daedalus
pnpm install
This installs dependencies defined in your project's package.json.

Important: Don't run sudo pnpm install inside your project. Use your normal WSL user account to avoid root-owned files.

You're almost there! Run hash -r first. I expect that to resolve the remaining issue.


yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ ./daedalus.sh setup

Checking this machine
  Ubuntu 26.04.1 LTS · x64 · WSL · apt-get

  ✓ python     3.14.4
  ✓ node       22.22.1
  ✓ pnpm       12.29.0
  ✓ git        2.53.0
  ✓ curl       8.18.0
  ! ollama     not found — optional, needed to answer
  ✓ disk       234 GB free
  · ram        15.4 GB
  · gpu        NVIDIA RTX 2000 Ada Generation Laptop GPU, 8188 MiB
  ✓ port 8000  free
  ✓ port 5173  free

Installing what's missing

  ollama: not found — optional, needed to answer
    $ curl -fsSL https://ollama.com/install.sh | sh
    (asks for your password: it installs system-wide)
    Install ollama? [y/N] y
>>> Cleaning up old version at /usr/local/lib/ollama
>>> Installing ollama to /usr/local
ERROR: This version requires zstd for extraction. Please install zstd and try again:
  - Debian/Ubuntu: sudo apt-get install zstd
  - RHEL/CentOS/Fedora: sudo dnf install zstd
  - Arch: sudo pacman -S zstd
  ✗ ollama: the install failed — run the command above yourself to see why

Configuration
  ✓ created .env from .env.example

Frontend dependencies
Packages are hard linked from the content-addressable store to the virtual store.
  Content-addressable store is at: /home/yewkwanghooi/.local/share/pnpm/store/v11
  Virtual store is at:             node_modules/.pnpm
Downloading @oxlint/binding-linux-x64-gnu@1.80.0: 6.53 MB/6.53 MB, done
Downloading @rolldown/binding-linux-x64-gnu@1.2.5: 8.16 MB/8.16 MB, done
Packages: +524 (100% downloaded)
↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓
Packages awaiting approval:
  @tanstack/router-plugin  skills

Run "pnpm approve" to review the packages awaiting approval.

✓ Lockfile passes supply-chain policies
✓ 1 project script ran: . prepare
· Lockfile is up to date, resolution step is skipped

Done in 3.9s using pnpm v12.29.0
  ✓ node modules installed

Backend virtualenv
  ✓ created backend/.venv
  ✓ chromadb  embedded  (data/chroma)
  ✓ python packages installed

Runtime directories
  ✓ data/ and logs/ ready

Database schema
  prefs: applied 001_initial_schema
  prefs: applied 002_model_endpoints
  prefs: applied 003_web_search
  prefs: applied 004_tool_policy
  prefs: applied 005_tool_policy_open_by_default
  prefs: applied 006_tool_locks
  prefs: applied 007_mcp_servers
  prefs: applied 008_tool_disabled
  prefs: applied 009_tool_mode
  audit: applied 001_initial_schema
  audit: applied 002_model_logs_engine_timings
  audit: applied 003_model_logs_cloud_source
  audit: applied 004_model_logs_host_and_chat_cloud
  audit: applied 005_rag_logs_traversal_path
  audit: applied 006_conversation_logs_pipeline
  audit: applied 007_conversation_logs_validation
  audit: applied 008_calibration_rerank_feedback
  audit: applied 009_rag_logs_origins
  audit: applied 010_model_logs_prompt_hash
  audit: applied 011_rag_logs_keyword_hits
  audit: applied 012_model_logs_seed_num_ctx
  audit: applied 013_model_logs_thinking
  audit: applied 014_rag_logs_rerank_ranks
  audit: applied 015_conversation_logs_origin
  chat: applied 001_initial_schema
  chat: applied 002_add_model_tag
  chat: applied 003_standalone_query
  chat: applied 004_title_source
  chat: applied 005_persona
  chat: applied 006_thinking
  chat: applied 007_forked_from
  chat: applied 008_forked_from_backfill
  chat: applied 009_device_id_rename
  chat: applied 010_device_id_rig
  chat: applied 011_session_origin
  corpus: applied 001_initial_schema
  corpus: applied 002_graph_authoring
  corpus: applied 003_graph_proposals
  corpus: applied 004_document_origin
  corpus: applied 005_page_ranges_embed_context
  corpus: applied 006_chunks_fts
  corpus: applied 007_source_url

Optional
  ! no Ollama reachable at http://localhost:11434
    Ollama is not installed on your machine.
    Would you like to install it natively now? [y/N]: y
    Running Linux installer (may prompt for sudo)...
>>> Cleaning up old version at /usr/local/lib/ollama
>>> Installing ollama to /usr/local
ERROR: This version requires zstd for extraction. Please install zstd and try again:
  - Debian/Ubuntu: sudo apt-get install zstd
  - RHEL/CentOS/Fedora: sudo dnf install zstd
  - Arch: sudo pacman -S zstd

Done
  Hot reload:  ./daedalus.sh dev
  One port:    ./daedalus.sh start
  After a pull: ./sync.sh

yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$

Good progress! Your Daedalus setup has completed successfully apart from Ollama. Your Node.js, pnpm, Python environment, frontend dependencies, backend dependencies and database migrations are all installed.

The Ollama installation failed for one simple reason: your Ubuntu installation is missing zstd.

1. Install zstd
Run:


bash
sudo apt update
sudo apt install -y zstd
Verify:


bash
zstd --version
2. Install Ollama again
Run the official installer:


bash
curl -fsSL https://ollama.com/install.sh | sh
This time it should get past the extraction error.

3. Start Ollama

bash
sudo service ollama start
Check:


bash
ollama --version
Check whether the API is responding:


bash
curl http://localhost:11434/api/tags
You should receive JSON, even if you haven't downloaded any models yet.

4. Download an AI model
Your GPU is an NVIDIA RTX 2000 Ada Laptop GPU with 8 GB VRAM.

I'd start with these models:

Qwen: AI チャットアシスタント | AI Dreamhub
 
Qwen 2.5 3B

Recommended starting point
Lightweight

Good for general questions

Suitable for testing local inference


bash
ollama pull qwen2.5:3b
Qwen: AI チャットアシスタント | AI Dreamhub
 
Qwen 2.5 7B

More capable reasoning and coding

Higher memory requirements


bash
ollama pull qwen2.5:7b
Llama AI: Mô Hình Xử Lý Ngôn Ngữ Lớn Phát Triển Bởi Meta AI
 
Llama 3.2 3B

Lightweight general-purpose model

Useful for experimentation


bash
ollama pull llama3.2:3b
You don't need to download all three. Start with Qwen 2.5 3B.

5. Check NVIDIA GPU support
Run:


bash
nvidia-smi
Then run your model:


bash
ollama run qwen2.5:3b
While the model is generating a response, open another terminal and run:


bash
watch -n 1 nvidia-smi
This lets you monitor GPU memory usage.

6. Start Daedalus
Once Ollama is running:


bash
cd ~/projects/Daedalus
./daedalus.sh dev
Your setup summary:

Component

Status

Ubuntu WSL

Ready

Python 3.14.4

Ready

Node.js 22

Ready

pnpm 12

Ready

Git

Ready

Frontend dependencies

Ready

Backend virtualenv

Ready

Database migrations

Ready

Ollama

Needs
zstd

One thing to remember: Daedalus says Ollama is optional, so you can already try ./daedalus.sh dev without it. If Daedalus needs a local model to answer questions, install Ollama first.

My suggestion: install zstd, get Ollama running, and then test Daedalus with your local GPU.


1967 kB / 250 GB available

Get:1 http://archive.ubuntu.com/ubuntu resolute-updates/main amd64 zstd amd64 1.5.7+dfsg-3ubuntu0.1 [669 kB]
Fetched 669 kB in 2s (421 kB/s)
Selecting previously unselected package zstd.
(Reading database ... 123501 files and directories currently installed.)
Preparing to unpack .../zstd_1.5.7+dfsg-3ubuntu0.1_amd64.deb ...
Unpacking zstd (1.5.7+dfsg-3ubuntu0.1) ...
Setting up zstd (1.5.7+dfsg-3ubuntu0.1) ...
Processing triggers for man-db (2.13.1-1build1) ...
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ zstd --version
*** Zstandard CLI (64-bit) v1.5.7, by Yann Collet ***
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$ curl -fsSL https://ollama.com/install.sh | sh
>>> Cleaning up old version at /usr/local/lib/ollama
>>> Installing ollama to /usr/local
>>> Downloading ollama-linux-amd64.tar.zst
######################################################################## 100.0%
>>> Creating ollama user...
>>> Adding ollama user to render group...
>>> Adding ollama user to video group...
>>> Adding current user to ollama group...
>>> Creating ollama systemd service...
WARNING: systemd is not running
WARNING: see https://learn.microsoft.com/en-us/windows/wsl/systemd#how-to-enable-systemd to enable it
>>> Nvidia GPU detected.
>>> The Ollama API is now available at 127.0.0.1:11434.
>>> Install complete. Run "ollama" from the command line.
>>> The Ollama API is now available at 127.0.0.1:11434.
>>> Install complete. Run "ollama" from the command line.
yewkwanghooi@PRECISION_YEW:~/projects/Daedalus$

Excellent! 
Ollama
installed
successfully

Your WSL installation now detects your NVIDIA GPU, and Ollama has been installed successfully.

There is just one remaining configuration detail: systemd is not running in your WSL environment, so Ollama's automatic service startup isn't enabled yet.

I recommend enabling systemd rather than manually starting Ollama every time.

1. Enable systemd in WSL
Open your WSL terminal and run:


bash
sudo nano /etc/wsl.conf
Add:


ini
[boot]
systemd=true
If the file already contains other settings, preserve them and add the [boot] section rather than duplicating it.

Save using:

Ctrl + O

Enter

Ctrl + X

2. Restart WSL
Open Windows PowerShell (not Ubuntu) and run:


powershell
wsl --shutdown
Then reopen Ubuntu.

3. Verify systemd
Inside Ubuntu:


bash
systemctl is-system-running
You should see running or potentially degraded if some unrelated services have issues.

4. Start and enable Ollama

bash
sudo systemctl enable ollama
sudo systemctl start ollama
Check:


bash
systemctl status ollama
You want to see:


text
Active: active (running)
5. Download your first AI model
For your RTX 2000 Ada Laptop GPU (8 GB VRAM), start with:


bash
ollama pull qwen2.5:3b
Then test it:


bash
ollama run qwen2.5:3b
Ask it something like:


text
Explain how Python virtual environments work.
6. Verify GPU acceleration
Open another WSL terminal:


bash
nvidia-smi
You can also check Ollama's model allocation:


bash
ollama ps
Look at the PROCESSOR column to see whether the model is using GPU resources.

7. Start your Daedalus project
Once Ollama is running:


bash
cd ~/projects/Daedalus
./daedalus.sh dev
Your environment is now very close to being fully ready:

Ubuntu 26.04 WSL

Python 3.14

Node.js 22

pnpm 12

Git + SSH

Ollama

NVIDIA GPU detection

Daedalus frontend and backend dependencies

My next recommendation: Get systemd working first. This will make Ollama start automatically whenever you launch WSL, rather than requiring you to manually start the service.




sudo apt update
sudo apt install -y libpulse0 libpulse-mainloop-glib0


sudo apt update

sudo apt install -y \
libxcb-xinerama0 \
libxcb-cursor0 \
libxcb-icccm4 \
libxcb-image0 \
libxcb-keysyms1 \
libxcb-randr0 \
libxcb-render-util0 \
libxcb-shape0 \
libxcb-xfixes0 \
libxkbcommon-x11-0 \
libxcb-util1 \
libxcb1 \
libx11-xcb1 \
libx11-6 \
libxext6 \
libxrender1 \
libxi6 \
libsm6 \
libice6 \
libgl1 \
libegl1

PLUGIN=$(find "$VIRTUAL_ENV" -name libqxcb.so | head -n 1)

echo "$PLUGIN"

ldd "$PLUGIN" | grep "not found"


