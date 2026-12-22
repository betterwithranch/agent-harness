#!/usr/bin/env bash
set -eu
git init -q -b main
git config user.name dev
git config user.email dev@example.com
mkdir -p "$(dirname package.json)"
cat > package.json <<'EOF'
{"name": "todos", "private": true, "dependencies": {"react": "^19.0.0", "react-dom": "^19.0.0"}}
EOF
mkdir -p "$(dirname src/api.js)"
cat > src/api.js <<'EOF'
export async function getJson(path) {
  const response = await fetch(path);
  return await response.json();
}
EOF
mkdir -p "$(dirname src/TodoList.jsx)"
cat > src/TodoList.jsx <<'EOF'
import { useEffect, useState } from "react";
import { getJson } from "./api";

export function TodoList() {
  const [todos, setTodos] = useState([]);
  useEffect(() => {
    async function load() {
      setTodos(await getJson("/todos"));
    }
    load();
  }, []);
  const add = (todo) => {
    todos.push(todo);
    setTodos(todos);
  };
  return <ul onClick={() => add("new")}>{todos.map((t) => <li key={t}>{t}</li>)}</ul>;
}
EOF
mkdir -p "$(dirname src/App.jsx)"
cat > src/App.jsx <<'EOF'
import { TodoList } from "./TodoList";

export default function App() {
  return <TodoList />;
}
EOF
git add -A
git commit -qm base
git init -q --bare .git/origin.git
git remote add origin "$PWD/.git/origin.git"
git push -q origin main
git checkout -qb feature
mkdir -p "$(dirname src/TagList.jsx)"
cat > src/TagList.jsx <<'EOF'
import { useEffect, useState } from "react";
import { getJson } from "./api";

export function TagList() {
  const [tags, setTags] = useState([]);
  useEffect(() => {
    getJson("/tags").then((loaded) => setTags(loaded));
  }, []);
  const add = (tag) => {
    tags.push(tag);
    setTags(tags);
  };
  return <ul onClick={() => add("new")}>{tags.map((t) => <li key={t}>{t}</li>)}</ul>;
}
EOF
mkdir -p "$(dirname src/App.jsx)"
cat > src/App.jsx <<'EOF'
import { TagList } from "./TagList";
import { TodoList } from "./TodoList";

export default function App() {
  return (
    <>
      <TodoList />
      <TagList />
    </>
  );
}
EOF
git add -A
git commit -qm feature
