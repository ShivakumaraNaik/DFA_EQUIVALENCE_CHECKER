from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from collections import deque, namedtuple

app = Flask(__name__)
CORS(app)

ProductState = namedtuple("ProductState", ["s1", "s2"])

# --------------------------
# DFA Class
# --------------------------
class DFA:
    def __init__(self, states, alphabet, start, accepts, transitions):
        self.states = [str(s).strip() for s in states]
        self.alphabet = [str(a).strip() for a in alphabet]
        self.start = str(start).strip()
        self.accepts = [str(s).strip() for s in accepts]

        self.transitions = {}
        for (s, a), t in transitions.items():
            self.transitions[(s.strip(), a.strip())] = t.strip()

    def delta(self, state, symbol):
        key = (state.strip(), symbol.strip())
        if key in self.transitions:
            return self.transitions[key]
        raise KeyError(f"Missing transition for ({state},{symbol})")

    def make_total(self, sigma):
        sigma = [x.strip() for x in sigma]
        dead = "_dead_"
        while dead in self.states:
            dead += "_"

        if dead not in self.states:
            self.states.append(dead)

        for s in list(self.states):
            for a in sigma:
                if (s, a) not in self.transitions:
                    self.transitions[(s, a)] = dead

        for a in sigma:
            if a not in self.alphabet:
                self.alphabet.append(a)

    def is_accepting(self, state):
        return state.strip() in self.accepts


# --------------------------
# Equivalence Checker
# --------------------------
def are_equivalent(dfa1, dfa2):
    sigma = list(dict.fromkeys(dfa1.alphabet + dfa2.alphabet))

    dfa1.make_total(sigma)
    dfa2.make_total(sigma)

    start = ProductState(dfa1.start, dfa2.start)
    q = deque([start])
    parent = {start: None}

    while q:
        cur = q.popleft()
        s1, s2 = cur

        if dfa1.is_accepting(s1) != dfa2.is_accepting(s2):
            path = []
            node = cur
            while parent[node]:
                prev, sym = parent[node]
                path.append(sym)
                node = prev
            return False, "".join(reversed(path))

        for a in sigma:
            nxt = ProductState(dfa1.delta(s1, a), dfa2.delta(s2, a))
            if nxt not in parent:
                parent[nxt] = (cur, a)
                q.append(nxt)

    return True, None


# --------------------------
# Parser
# --------------------------
def parse_dfa_input(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) < 5:
        return None, "Invalid DFA format. Need at least 5 lines."

    try:
        states = [x.strip() for x in lines[0].split(":")[1].split(",")]
        alphabet = [x.strip() for x in lines[1].split(":")[1].split(",")]
        start = lines[2].split(":")[1].strip()
        accepts = [x.strip() for x in lines[3].split(":")[1].split(",")]

        transitions = {}
        for ln in lines[5:]:
            L, R = ln.split("->")
            s, a = L.split(",")
            transitions[(s.strip(), a.strip())] = R.strip()

        # Check for missing transitions and auto-fill
        for s in states:
            for a in alphabet:
                if (s, a) not in transitions:
                    transitions[(s, a)] = "_dead_"

        return DFA(states, alphabet, start, accepts, transitions), None

    except Exception as e:
        return None, f"Error parsing DFA: {str(e)}"


# --------------------------
# Routes
# --------------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/check', methods=['POST'])
def check_equivalence():
    data = request.get_json()
    dfa1_text = data.get('dfa1', '')
    dfa2_text = data.get('dfa2', '')

    if not dfa1_text.strip() or not dfa2_text.strip():
        return jsonify({
            'success': False,
            'message': 'Both DFA specifications are required'
        })

    # Parse DFA 1
    dfa1, error1 = parse_dfa_input(dfa1_text)
    if error1:
        return jsonify({
            'success': False,
            'message': f'DFA 1 Error: {error1}'
        })

    # Parse DFA 2
    dfa2, error2 = parse_dfa_input(dfa2_text)
    if error2:
        return jsonify({
            'success': False,
            'message': f'DFA 2 Error: {error2}'
        })

    # Check equivalence
    try:
        equivalent, counterexample = are_equivalent(dfa1, dfa2)
        
        if equivalent:
            return jsonify({
                'success': True,
                'equivalent': True,
                'message': 'DFAs are EQUIVALENT'
            })
        else:
            return jsonify({
                'success': True,
                'equivalent': False,
                'message': f'DFAs are NOT equivalent',
                'counterexample': counterexample if counterexample else ''
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error checking equivalence: {str(e)}'
        })


if __name__ == '__main__':
    app.run(debug=True, port=5000)