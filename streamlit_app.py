"""
AI HUB - Streamlit app (reuses the DSA classes in ai_hub.py)
Run locally:  streamlit run streamlit_app.py
"""
import random
import re
import time
import urllib.parse

import streamlit as st

from ai_hub import MasterAgent, binary_search_iter, binary_search_rec

st.set_page_config(page_title="AI Hub", page_icon="🤖", layout="wide")

if "m" not in st.session_state:
    st.session_state.m = MasterAgent()
    st.session_state.last = []
m = st.session_state.m

# ---------------- Sidebar
st.sidebar.title("🤖 AI Hub")
page = st.sidebar.radio("Menu", ["Master Agent", "History", "AI Tools", "Agent Network",
                                 "Hash Map", "Time Complexity"])
st.sidebar.divider()
st.sidebar.metric("AI Tools", len(m.sorted_names))
st.sidebar.metric("Agents", len(m.agents))

# ---------------- Header + banner
st.title("AI Hub: Multi-Agent Assistant")
st.markdown(
    "<div style='padding:16px;border-radius:12px;background:linear-gradient(120deg,#4b2fd6,#0e8fb0);color:white'>"
    "<b>One prompt, the right AI agent.</b> The Master Agent finds the best agent with a Hash Map "
    "and runs the workflow through a Graph.</div>", unsafe_allow_html=True)
st.write("")


def chain(items):
    return " → ".join(f"`{x}`" for x in items) + " → null" if items else "_Empty_"


# ---------------- Pages
if page == "Master Agent":
    ex = st.selectbox("Quick examples", ["Type my own...", "draw a logo for my cafe",
                                         "make a video about cats", "write python code for a website",
                                         "research AI marketing trends"])
    prompt = st.text_input("Your prompt", value="" if ex.startswith("Type") else ex)
    if st.button("Send", type="primary") and prompt.strip():
        prompt = prompt.strip()
        m.history.insert_end(prompt)
        m.browser.visit(prompt)
        m.recent.add(prompt)
        matched = []
        for w in re.findall(r"[a-z0-9]+", prompt.lower()):
            a = m.keywords.get(w)
            if a and a not in matched:
                matched.append(a)
        if not matched:
            st.info("No keyword matched, using the default Writing agent.")
            matched = ["Writing"]
        st.success("Hash lookup matched: " + ", ".join(matched))
        st.session_state.last = []
        for target in matched:
            pipe = m.graph.shortest_path("Writing", "Video") if target == "Video" else [target]
            st.session_state.last += pipe
            with st.expander(f"{target} request: {' → '.join(pipe)}", expanded=True):
                for name in pipe:
                    tool = random.choice(m.agents[name].tools)
                    st.write(f"**{name} Agent** used `{tool}` for: \"{prompt}\"")
                    if name == "Image":
                        st.image("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
                                 + "?width=512&height=384&nologo=true")

elif page == "History":
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Prompt history (Singly LL)")
        rev = st.checkbox("Show reversed (O(n) reverse)")
        if rev:
            m.history.reverse()
        st.markdown(chain(m.history.to_list()))
        if rev:
            m.history.reverse()
    with c2:
        st.subheader("Last 5 prompts (Circular LL)")
        st.markdown(chain(m.recent.to_list()))
    st.subheader("Back / Forward (Doubly LL)")
    b1, b2, _ = st.columns([1, 1, 6])
    msg = None
    if b1.button("← Back"):
        msg = m.browser.back()
    if b2.button("Forward →"):
        msg = m.browser.forward()
    cur = m.browser.current.data if m.browser.current else None
    st.write(f"Currently at: **{cur}**" if cur else "Send some prompts first.")

elif page == "AI Tools":
    c1, c2 = st.columns(2)
    agent = c1.selectbox("Filter by agent", ["All agents"] + list(m.agents))
    q = c2.text_input("Search a tool (BST + Binary Search)", placeholder="e.g. Claude")
    if q:
        path, cur, found = [], m.bst.root, None
        while cur:
            path.append(cur.key)
            if q.lower() == cur.key.lower():
                found = cur
                break
            cur = cur.left if q.lower() < cur.key.lower() else cur.right
        if found:
            st.success(f"Found **{found.key}** → {found.agent} Agent")
            st.write("BST path (" + str(len(path)) + " steps): " + " → ".join(path))
            st.caption(f"Binary search index: iterative={binary_search_iter(m.sorted_names, q)}, "
                       f"recursive={binary_search_rec(m.sorted_names, q, 0, len(m.sorted_names) - 1)}")
        else:
            st.warning("Tool not found.")
    tools = m.sorted_names if agent == "All agents" else m.agents[agent].tools
    st.subheader("Tools")
    st.write(", ".join(tools))
    t = st.selectbox("BST traversal", ["Inorder", "Preorder", "Postorder"])
    order = {"Inorder": m.bst.inorder, "Preorder": m.bst.preorder, "Postorder": m.bst.postorder}[t]()
    st.caption(f"Tree height: {m.bst.height()}")
    st.write(", ".join(order))

elif page == "Agent Network":
    nodes = list(m.graph.adj)
    c1, c2 = st.columns(2)
    with c1:
        algo = st.selectbox("Traversal", ["BFS", "DFS"])
        start = st.selectbox("Start node", nodes)
        st.markdown(chain(m.graph.bfs(start) if algo == "BFS" else m.graph.dfs(start)))
        st.caption("Complexity: O(V+E)")
    with c2:
        s1 = st.selectbox("Path from", nodes, index=nodes.index("Research"))
        s2 = st.selectbox("Path to", nodes, index=nodes.index("Video"))
        path = m.graph.shortest_path(s1, s2)
        st.markdown(chain(path) if path else "_No path_")
    hl = set(path or st.session_state.last)
    dot = "digraph G { bgcolor=transparent; node [shape=circle style=filled fillcolor=white]; "
    for n in nodes:
        if n in hl:
            dot += f'"{n}" [fillcolor="#7c5cff" fontcolor=white]; '
    for u, vs in m.graph.adj.items():
        for v in vs:
            dot += f'"{u}" -> "{v}"; '
    st.graphviz_chart(dot + "}")

elif page == "Hash Map":
    hm = m.keywords
    st.write(f"{hm.count} keywords, {hm.size} buckets, {hm.collisions} collisions handled by chaining.")
    k = st.text_input("Test a keyword", placeholder="e.g. video").strip().lower()
    if k:
        st.info(f'hash("{k}") = bucket {hm._hash(k)} → {hm.get(k) or "no agent"}')
    for i, chain_ in enumerate(hm.buckets):
        st.write(f"**[{i}]** " + (" → ".join(x for x, _ in chain_) if chain_ else "empty"))

else:
    if st.button("Run benchmark (1,000,000 items)", type="primary"):
        n = 1_000_000
        arr = list(range(n))
        target = n - 1
        t0 = time.perf_counter()
        for x in arr:
            if x == target:
                break
        lin = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter()
        lo, hi, steps = 0, n - 1, 0
        while lo <= hi:
            steps += 1
            mid = (lo + hi) // 2
            if arr[mid] == target:
                break
            lo, hi = (mid + 1, hi) if arr[mid] < target else (lo, mid - 1)
        b = (time.perf_counter() - t0) * 1000
        c1, c2 = st.columns(2)
        c1.metric("Linear search O(n)", f"{lin:.3f} ms")
        c2.metric("Binary search O(log n)", f"{b:.5f} ms", f"{steps} steps")
    st.table({"Operation": ["HashMap put/get", "BST insert/search", "Binary search",
                            "Linked list insert end/search", "Circular / Doubly list ops", "Graph BFS / DFS"],
              "Best": ["O(1)", "O(log n)", "O(1)", "O(1)", "O(1)", "O(V+E)"],
              "Average": ["O(1)", "O(log n)", "O(log n)", "O(n)", "O(1)", "O(V+E)"],
              "Worst": ["O(n)", "O(n)", "O(log n)", "O(n)", "O(1)", "O(V+E)"]})

# ---------------- Footer
st.divider()
st.caption("AI Hub © 2026 · Data Structures & Algorithms Final Project · Hash · Graph · Tree · Linked List · Binary Search")