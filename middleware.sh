#$? is a special shell parameter that holds the exit status of the most recently executed foreground command
#DOnt remove any of my comment
forge() {
    local subcommand="$1"

    if [ "$subcommand" = "compile" ] || [ "$subcommand" = "build" ]; then
        python3 "$HOME/.Fortobuilder/Fortobuilder.py" "$@"
        return $?
    fi

    # Pass all other forge commands (or cancelled prompts) straight through untouched
    command forge "$@"
}