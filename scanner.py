import re
from pathlib import Path
import sys


KEYWORDS = {
    'analysis', 'end', 'load', 'from', 'with',
    'let', 'keep', 'where', 'sort', 'by',
    'asc', 'desc', 'show', 'plot', 'bar',
    'line', 'if', 'then', 'otherwise',
    'done', 'number', 'text'
}


TOKEN_PATTERNS = {
    'IDENTIFIER': re.compile(r'[A-Za-z][A-Za-z0-9_]{0,15}'),
    'NUMBER': re.compile(r'[0-9]{1,10}(\.[0-9]+)?'),
    'TEXT': re.compile(r'"[^"\r\n]*"'),
    'OPERATOR': re.compile(r'==|!=|<=|>=|=|\+|-|\*|/|<|>'),
    'DELIMITER': re.compile(r'[(),.]'),
    'COMMENT': re.compile(r'\#[^\r\n]*')
}


FULL_IDENTIFIER = re.compile(
    r'[A-Za-z][A-Za-z0-9_]*'
)

NUMBER_CANDIDATE = re.compile(
    r'[0-9]+(?:\.[0-9]+)*(?:[A-Za-z_][A-Za-z0-9_]*)?'
)



def scan(source_code):

    tokens = []
    symbol_table = {}
    errors = []


    for line_number, line in enumerate(
        source_code.splitlines(), start=1
    ):

        pos = 0

        while pos < len(line):

            char = line[pos]

            if char.isspace():
                pos += 1
                continue

            if char == '#':
                break

            if char == '"':

                match = TOKEN_PATTERNS['TEXT'].match(
                    line, pos
                )

                if match:
                    tokens.append({
                        'type': 'TEXT',
                        'line': line_number,
                        'lexeme': match.group()
                    })

                    pos = match.end()

                else:
                    errors.append({
                        'line': line_number,
                        'message': 'Unclosed text literal (missing closing quote)'
                    })

                    break

                continue

            if re.match(r'[A-Za-z]', char):

                match = FULL_IDENTIFIER.match(line, pos)

                word = match.group()
                name = word.lower()

                if len(word) > 16:

                    errors.append({
                        'line': line_number,
                        'message': f'Identifier longer than 16 characters: {word}'
                    })

                else:

                    category = (
                        'KEYWORD'
                        if name in KEYWORDS
                        else 'IDENTIFIER'
                    )

                    tokens.append({
                        'type': category,
                        'line': line_number,
                        'lexeme': name
                    })

                    if category == 'IDENTIFIER':
                        symbol_table.setdefault(
                            name, line_number
                        )

                pos = match.end()
                continue

            if char.isascii() and char.isdigit():

                match = NUMBER_CANDIDATE.match(
                    line, pos
                )

                candidate = match.group()

                if TOKEN_PATTERNS['NUMBER'].fullmatch(
                    candidate
                ):

                    tokens.append({
                        'type': 'NUMBER',
                        'line': line_number,
                        'lexeme': candidate
                    })

                else:

                    errors.append({
                        'line': line_number,
                        'message': f'Malformed number: {candidate}'
                    })

                pos = match.end()
                continue

            operator_match = TOKEN_PATTERNS[
                'OPERATOR'
            ].match(line, pos)

            if operator_match:

                tokens.append({
                    'type': 'OPERATOR',
                    'line': line_number,
                    'lexeme': operator_match.group()
                })

                pos = operator_match.end()
                continue

            delimiter_match = TOKEN_PATTERNS[
                'DELIMITER'
            ].match(line, pos)

            if delimiter_match:

                tokens.append({
                    'type': 'DELIMITER',
                    'line': line_number,
                    'lexeme': delimiter_match.group()
                })

                pos = delimiter_match.end()
                continue

            errors.append({
                'line': line_number,
                'message': f'Unknown symbol: {char}'
            })

            pos += 1

    return tokens, symbol_table, errors



def format_results(tokens, symbol_table, errors):

    lines = [
        f'Total tokens: {len(tokens)}',
        '',
        'TOKENS'
    ]

    for token in tokens:
        lines.append(
            f"<{token['type']}, {token['line']}, {token['lexeme']}>"
        )

    lines.extend([
        '',
        'SYMBOL TABLE',
        'Identifier | First line'
    ])

    for name, line in symbol_table.items():
        lines.append(f'{name} | {line}')

    lines.extend([
        '',
        'LEXICAL ERRORS'
    ])

    if errors:

        for error in errors:
            lines.append(
                f"Line {error['line']}: {error['message']}"
            )

    else:
        lines.append('No lexical errors.')

    return '\n'.join(lines)



if __name__ == '__main__':

    if len(sys.argv) != 2:
        print(
            'Usage: python scanner.py tests/valid_1.sift'
        )
        raise SystemExit(2)

    path = Path(sys.argv[1])

    source = path.read_text(encoding='utf-8')

    tokens, symbol_table, errors = scan(source)

    print(
        format_results(tokens, symbol_table, errors)
    )
