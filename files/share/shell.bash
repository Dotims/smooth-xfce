# Interactive bash additions, sourced by ~/.bashrc (install.sh adds the line). Every tool is
# optional: without it, its part is left out.

# History: 100 000 commands with their time, written after every command, so a new terminal
# already has what the others ran
HISTSIZE=100000
HISTFILESIZE=100000
HISTCONTROL=ignoreboth
HISTTIMEFORMAT='%F %T  '
shopt -s histappend cmdhist
[[ $PROMPT_COMMAND == *'history -a'* ]] || PROMPT_COMMAND="${PROMPT_COMMAND:+$PROMPT_COMMAND; }history -a"

# fzf: Ctrl+R searches the history as you type, Ctrl+T puts a file path on the line, Alt+C goes
# into a folder below this one
if command -v fzf >/dev/null; then
  export FZF_DEFAULT_OPTS="--height 45% --layout reverse --border rounded --info inline-right \
--color fg:#c0caf5,hl:#7aa2f7,fg+:#c0caf5,bg+:#283457,hl+:#7dcfff,info:#565f89,prompt:#7aa2f7 \
--color pointer:#7dcfff,marker:#9ece6a,spinner:#bb9af7,header:#565f89,border:#3b4261"
  if command -v fd >/dev/null; then
    export FZF_DEFAULT_COMMAND='fd --type f --hidden --exclude .git'
    export FZF_CTRL_T_COMMAND=$FZF_DEFAULT_COMMAND
    export FZF_ALT_C_COMMAND='fd --type d --hidden --exclude .git'
  fi
  command -v bat >/dev/null &&
    export FZF_CTRL_T_OPTS="--preview 'bat --color=always --style=numbers --line-range=:200 {}'"
  eval "$(fzf --bash)"
fi

# zoxide: `z part` goes to the most used folder whose path matches, `zi` picks from a list
command -v zoxide >/dev/null && eval "$(zoxide init bash)"

# eza: listings with icons and git state; plain ls stays as it is
if command -v eza >/dev/null; then
  alias ll='eza -l --group-directories-first --git --icons=auto'
  alias la='eza -la --group-directories-first --git --icons=auto'
  alias lt='eza --tree --level=2 --group-directories-first --icons=auto'
fi

# bat: the terminal's own colours, also for man pages
if command -v bat >/dev/null; then
  export BAT_THEME=ansi
  export MANPAGER="sh -c 'col -bx | bat -l man -p'" MANROFFOPT='-c'
fi
