# Fortobuilder shell middleware for forge
forge() {
# local subcommand="$1" creates a variable called subcommand scoped just to the forge() function, stores $1 in it,
    local subcommand="$1"

    # Check if the user ran 'forge compile' or 'forge build'
    if [ "$subcommand" = "compile" ] || [ "$subcommand" = "build" ]; then
        # The -t there stands for terminal (TTY), not time—and 0 is file descriptor 0, which is standard input (stdin
        if [ -t 0 ]; then
            printf "A foundry command Intercepted 'forge %s' which requires an active internet connection. do you want to resolve dependencies locally using fortobuilder: " "$subcommand"
            read -r user_answer

            if [ "$user_answer" = "yes" ] || [ "$user_answer" = "y" ] || [ "$user_answer" = "Y" ]; then
                python3 "$HOME/.Fortobuilder/Fortobuilder.py" "$@" || return $?
            else
                echo "[Fortobuilder] Cancelled."
                #we didn't return here because we want to continue to the next command, which is the original forge command
            fi
        fi
    fi

    # Pass all other forge commands straight through untouchedif ! grep -F -x "$SOURCE_LINE" "$BASHRC_FILE" >/dev/null 2>&1; then
    command forge "$@"
    #A Bash built-in keyword that forces Bash to look for an external executable or built-in command
    #$@ is a special variable that represents all the arguments passed to the function or script except from the first argument $0
}