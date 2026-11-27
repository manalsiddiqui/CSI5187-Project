import sys
sys.path.append("..")
import arguments

UPGRADE_MESSAGE = '''
Your bash completions script is from a different version of borgmatic than is
currently installed. Please upgrade your script so your completions match the
command-line flags in your installed borgmatic! Try this to upgrade:

    sudo sh -c "borgmatic --bash-completion > $BASH_SOURCE"
    source $BASH_SOURCE
'''


def parser_flags(parser):
    '''
    Given an argparse.ArgumentParser instance, return its argument flags in a space-separated
    string.
    '''
    return ' '.join(option for action in parser._actions for option in action.option_strings)


def bash_completion():
    '''
    Return a bash completion script for the borgmatic command. Produce this by introspecting
    borgmatic's command-line argument parsers.
    '''
    top_level_parser, subparsers = arguments.make_parsers()
    global_flags = parser_flags(top_level_parser)
    actions = ' '.join(subparsers.choices.keys())

    # Avert your eyes.
    return '\n'.join(
        (
            'check_version() {',
            '    local this_script="$(cat "$BASH_SOURCE" 2> /dev/null)"',
            '    local installed_script="$(borgmatic --bash-completion 2> /dev/null)"',
            '    if [ "$this_script" != "$installed_script" ] && [ "$installed_script" != "" ];'
            '        then cat << EOF\n%s\nEOF' % UPGRADE_MESSAGE,
            '    fi',
            '}',
            'complete_borgmatic() {',
        )
        + tuple(
            '''    if [[ " ${COMP_WORDS[*]} " =~ " %s " ]]; then
        COMPREPLY=($(compgen -W "%s %s %s" -- "${COMP_WORDS[COMP_CWORD]}"))
        return 0
    fi'''
            % (action, parser_flags(subparser), actions, global_flags)
            for action, subparser in subparsers.choices.items()
        )
        + (
            '    COMPREPLY=($(compgen -W "%s %s" -- "${COMP_WORDS[COMP_CWORD]}"))'
            % (actions, global_flags),
            '    (check_version &)',
            '}',
            '\ncomplete -o bashdefault -o default -F complete_borgmatic borgmatic',
        )
    )

if __name__ == "__main__":
    ###byedill###import dill
    import os
    import argparse
    from argparse import  ArgumentParser
    isT=True
    # for l in os.listdir("D:/fse/python_test/repos/witten---atticmatic/data_passk_platform1/62b45679d7d32e5b55cc83a9/"):
    #     f = open("D:/fse/python_test/repos/witten---atticmatic/data_passk_platform1/62b45679d7d32e5b55cc83a9/"+l, "rb")
    #     content = dill.load(f)
    #     f.close()
    #     if isinstance(content["input"]["args"][0]["bytes"],bytes):
    #         args0=dill.loads(content["input"]["args"][0]["bytes"])
    #     else:
    #         args0=content["input"]["args"][0]["bytes"]
    #     print(args0)
    args0, args1 = arguments.make_parsers()
        # args0 = ArgumentParser(prog='pytest',
        #                        usage=None,
        #                        description='\n            Simple, configuration-driven backup software for servers and workstations. If none of\n            the action options are given, then borgmatic defaults to: prune, compact, create, and\n            check.\n            ',
        #                        formatter_class= argparse.HelpFormatter,
        #                     conflict_handler='error',
        #                        add_help=True)

    target = '-h --help -c --config --excludes -n --dry-run -nc --no-color -v --verbosity --syslog-verbosity --log-file-verbosity --monitoring-verbosity --log-file --override --no-environment-interpolation --bash-completion --version'
    res0 = parser_flags(args0)
    if not res0 == target:
        isT=False

    subparser = args1.choices['init']
    res = parser_flags(subparser)
    target = '-e --encryption --source-repository --other-repo --copy-crypt-key --append-only --storage-quota --make-parent-dirs -h --help'
    if res != target:
        isT=False
        # if not ( dill.dumps(res0)== dill.dumps(content["output"][0])):
        #     isT=False
        #     break
    if not isT:
        raise Exception("Result not True!!!")



