"""
build_full_inventory.py
Recursively inventories all coding projects on Desktop and in _Organized Desktop.
Outputs PROJECT_INDEX.md and project-catalog.json to:
  1. C:\\Users\\Owner\\Desktop\\AstraOrganized\\
  2. C:\\Users\\Owner\\Desktop\\project-inventory\\
"""

import os
import json
import re
import datetime
from pathlib import Path

DESKTOP_PATH = r"C:\Users\Owner\Desktop"
OUTPUT_DIRS = [
    r"C:\Users\Owner\Desktop\AstraOrganized",
    r"C:\Users\Owner\Desktop\project-inventory"
]

SKIP_DIR_NAMES = {
    'node_modules', 'bin', 'obj', '.next', 'dist', 'build', 'out',
    '.venv', 'venv', '__pycache__', '.git', '.turbo', '.cache',
    'AstraOrganized', 'project-inventory', 'masterdocs', '$RECYCLE.BIN'
}

def clean_rel_path(path):
    rel = os.path.relpath(path, DESKTOP_PATH)
    return rel.replace('\\', '/')

def find_inspected_files(root):
    inspected = []
    candidates = ['README.md', 'readme.md', 'package.json', 'SPEC.md', 'JOURNAL.md', 'PHASE_PLANS.md', 'docker-compose.yml', 'requirements.txt', 'pyproject.toml']
    for c in candidates:
        fp = os.path.join(root, c)
        if os.path.isfile(fp):
            inspected.append(c)
    
    # check for csproj or sln
    try:
        for item in os.listdir(root):
            if item.endswith('.csproj') or item.endswith('.sln'):
                inspected.append(item)
    except Exception:
        pass
    return inspected

def inspect_project(proj_path, category):
    proj_name = os.path.basename(proj_path)
    proj_id = "proj-" + re.sub(r'[^a-zA-Z0-9_-]', '-', proj_name.lower().strip('.')).strip('-')
    
    inspected_files = find_inspected_files(proj_path)
    
    # Read README if present
    readme_text = ""
    for r in ['README.md', 'readme.md', 'SPEC.md', 'ARCHITECTURE.md']:
        rf = os.path.join(proj_path, r)
        if os.path.isfile(rf):
            try:
                with open(rf, 'r', encoding='utf-8', errors='ignore') as f:
                    readme_text = f.read(2500)
                break
            except Exception:
                pass

    # Read package.json if present
    pkg_data = {}
    pkg_file = os.path.join(proj_path, 'package.json')
    if os.path.isfile(pkg_file):
        try:
            with open(pkg_file, 'r', encoding='utf-8', errors='ignore') as f:
                pkg_data = json.load(f)
        except Exception:
            pass

    # Detect files & languages
    langs = set()
    frameworks = set()
    has_git = os.path.isdir(os.path.join(proj_path, '.git'))
    has_docker = os.path.isfile(os.path.join(proj_path, 'docker-compose.yml')) or os.path.isfile(os.path.join(proj_path, 'Dockerfile'))
    has_tests = False
    
    # Quick shallow scan of code files
    file_count = 0
    try:
        for r, d_list, f_list in os.walk(proj_path):
            d_list[:] = [d for d in d_list if d not in SKIP_DIR_NAMES and not d.startswith('.')]
            depth = len(Path(r).relative_to(Path(proj_path)).parts)
            if depth > 3:
                d_list.clear()
            for f in f_list:
                file_count += 1
                fl = f.lower()
                if fl.endswith('.ts') or fl.endswith('.tsx'):
                    langs.add('TypeScript')
                elif fl.endswith('.js') or fl.endswith('.jsx') or fl.endswith('.mjs'):
                    langs.add('JavaScript')
                elif fl.endswith('.cs'):
                    langs.add('C#')
                elif fl.endswith('.py'):
                    langs.add('Python')
                elif fl.endswith('.html'):
                    langs.add('HTML')
                elif fl.endswith('.go'):
                    langs.add('Go')
                elif fl.endswith('.rs'):
                    langs.add('Rust')
                elif fl.endswith('.css') or fl.endswith('.scss'):
                    langs.add('CSS')
                
                if 'test' in fl or 'spec' in fl:
                    has_tests = True
    except Exception:
        pass

    # Framework detection
    deps = {}
    if isinstance(pkg_data, dict):
        deps.update(pkg_data.get('dependencies', {}))
        deps.update(pkg_data.get('devDependencies', {}))

    dep_keys = set(deps.keys())
    if 'next' in dep_keys: frameworks.add('Next.js')
    if 'react' in dep_keys or 'react-dom' in dep_keys: frameworks.add('React')
    if 'express' in dep_keys: frameworks.add('Express.js')
    if 'fastify' in dep_keys: frameworks.add('Fastify')
    if 'prisma' in dep_keys or '@prisma/client' in dep_keys: frameworks.add('Prisma')
    if 'knex' in dep_keys: frameworks.add('Knex.js')
    if 'socket.io' in dep_keys or 'socket.io-client' in dep_keys: frameworks.add('Socket.io')
    if 'tailwindcss' in dep_keys: frameworks.add('Tailwind CSS')
    if 'vite' in dep_keys: frameworks.add('Vite')
    if 'dexie' in dep_keys: frameworks.add('Dexie.js (IndexedDB)')
    if '@supabase/supabase-js' in dep_keys: frameworks.add('Supabase')
    if 'zustand' in dep_keys: frameworks.add('Zustand')
    if 'playwright' in dep_keys or '@playwright/test' in dep_keys: frameworks.add('Playwright')
    if 'vitest' in dep_keys: frameworks.add('Vitest')
    if has_docker: frameworks.add('Docker')

    # .NET detection
    cs_files = [f for f in inspected_files if f.endswith('.csproj') or f.endswith('.sln')]
    if cs_files or 'C#' in langs:
        frameworks.add('.NET 8/9')
        if any('Api' in f for f in cs_files):
            frameworks.add('ASP.NET Core Web API')

    # Python detection
    if 'Python' in langs:
        if 'django' in readme_text.lower(): frameworks.add('Django')
        if 'fastapi' in readme_text.lower(): frameworks.add('FastAPI')
        if 'flask' in readme_text.lower(): frameworks.add('Flask')
        if 'playwright' in readme_text.lower(): frameworks.add('Playwright Python')

    # Derive Purpose
    purpose = ""
    if pkg_data.get('description'):
        purpose = pkg_data['description']
    elif readme_text:
        # Grab first meaningful sentence from README
        lines = [l.strip() for l in readme_text.split('\n') if l.strip() and not l.strip().startswith('#') and not l.strip().startswith('>')]
        if lines:
            first_p = lines[0]
            sentences = re.split(r'(?<=[.!?])\s+', first_p)
            if sentences:
                purpose = sentences[0].strip()
    
    if not purpose:
        purpose = f"Application project or component in {proj_name}."

    if len(purpose) > 160:
        purpose = purpose[:157] + "..."

    # Apparent State
    # Rules:
    # - working-looking: has package.json/csproj, code files, configs, looks coherent
    # - partial: has incomplete scaffolding, stub files, or unfulfilled README phases
    # - tutorial: structured as curriculum/teaching lessons (e.g. jstrain, codex, tutorials)
    # - unknown: minimal files, no clear entrypoint
    apparent_state = "unknown"
    is_tutorial_flag = any(k in proj_name.lower() or k in category.lower() for k in ['train', 'tut', 'drill', 'learn', 'bootcamp', 'curriculum'])
    
    if is_tutorial_flag:
        apparent_state = "tutorial"
    elif file_count == 0:
        apparent_state = "unknown (empty or stub)"
    elif (pkg_data or cs_files) and file_count > 10:
        # Check if clearly partial
        if 'scaffold' in readme_text.lower() or 'todo' in readme_text.lower() or 'not yet implemented' in readme_text.lower() or 'wip' in readme_text.lower():
            apparent_state = "partial"
        else:
            apparent_state = "working-looking"
    elif file_count > 0:
        apparent_state = "partial"

    # Notable implemented features
    features = []
    if has_git: features.append("Git version control")
    if has_docker: features.append("Docker containerization")
    if has_tests: features.append("Automated test suite (unit/E2E)")
    if 'Next.js' in frameworks: features.append("Next.js App Router / SSR")
    if 'Prisma' in frameworks: features.append("Prisma ORM schema & migrations")
    if 'Socket.io' in frameworks or 'WebSocket' in readme_text: features.append("Real-time WebSocket streaming")
    if 'Dexie.js (IndexedDB)' in frameworks: features.append("Offline-first client persistence")
    if 'Tailwind CSS' in frameworks: features.append("Tailwind CSS styling")
    if '.NET 8/9' in frameworks: features.append("Clean Architecture / C# Web API")

    # Useful learning material
    learning_material = []
    for doc in ['JOURNAL.md', 'PHASE_PLANS.md', 'LEARNING-JOURNAL.md', 'SPEC.md', 'HANDOFF.md', 'TESTING.md', 'docsclaude', 'docs', 'fabledocs']:
        if os.path.exists(os.path.join(proj_path, doc)):
            learning_material.append(doc)
    if 'sprint' in readme_text.lower():
        learning_material.append("Sprint-by-sprint curriculum guides")

    return {
        "id": proj_id,
        "name": proj_name,
        "path": proj_path,
        "category": category,
        "purpose": purpose,
        "languages": sorted(list(langs)),
        "frameworks": sorted(list(frameworks)),
        "apparent_state": apparent_state,
        "features": features,
        "learning_material": learning_material,
        "inspected_files": inspected_files,
        "file_count_approx": file_count,
        "last_reviewed": "2026-09-06"
    }

def detect_duplicates(projects):
    # Cross-reference project names and slugs to find duplicates
    proj_map = {}
    for p in projects:
        base = re.sub(r'[^a-zA-Z0-9]', '', p["name"].lower())
        # strip common suffixes
        clean_base = re.sub(r'(app|temp|main|v1|v2|js|py)$', '', base)
        if clean_base not in proj_map:
            proj_map[clean_base] = []
        proj_map[clean_base].append(p)

    for p in projects:
        p["related_projects"] = []
        base = re.sub(r'[^a-zA-Z0-9]', '', p["name"].lower())
        clean_base = re.sub(r'(app|temp|main|v1|v2|js|py)$', '', base)
        
        matches = proj_map.get(clean_base, [])
        for m in matches:
            if m["id"] != p["id"]:
                p["related_projects"].append({
                    "name": m["name"],
                    "path": clean_rel_path(m["path"]),
                    "evidence": f"Similar naming root '{clean_base}' ({m['apparent_state']})"
                })

def discover_all_projects():
    projects = []
    skipped_folders = []

    # 1. Desktop Root Scan
    desktop_entries = os.listdir(DESKTOP_PATH)
    for entry in desktop_entries:
        if entry in SKIP_DIR_NAMES or entry.startswith('.'):
            # check if hidden dotnet or git projects like .netramp, .netstripe, .nethris
            if not (entry.startswith('.net') and len(entry) > 4):
                continue
        
        full_path = os.path.join(DESKTOP_PATH, entry)
        if not os.path.isdir(full_path):
            continue
        
        if entry == '_Organized Desktop':
            continue

        # Check special collections
        if entry == 'newcodexJS':
            # Contains 19 curriculum subprojects
            for sub in os.listdir(full_path):
                sp = os.path.join(full_path, sub)
                if os.path.isdir(sp) and not sub.startswith('.'):
                    projects.append(inspect_project(sp, "Curriculum & Reference Collections (newcodexJS)"))
            continue
        
        if entry == 'newcodex3':
            projects.append(inspect_project(full_path, "Curriculum & Reference Collections (newcodex3)"))
            continue

        if entry in ['netsnapshot', 'netsnapshot1']:
            projects.append(inspect_project(full_path, "Curriculum & Reference Collections (netsnapshot)"))
            continue

        # Categorize desktop root project
        cat = "Desktop Root Applications & Services"
        if entry.startswith('.net') or 'net' in entry.lower() or os.path.exists(os.path.join(full_path, f"{entry}.sln")):
            cat = "Desktop .NET Systems"
        elif 'grokbuild' in entry.lower():
            cat = "Grok Full-Stack Domain Clones"
        elif any(k in entry.lower() for k in ['tut', 'learn', 'interview', 'harness']):
            cat = "Tutorials, Training & Drills"
        elif any(k in entry.lower() for k in ['plan', 'doc', 'readme', 'resume']):
            cat = "Documentation, Notes & Master Plans"

        projects.append(inspect_project(full_path, cat))

    # 2. _Organized Desktop Scan
    organized_root = os.path.join(DESKTOP_PATH, '_Organized Desktop')
    if os.path.isdir(organized_root):
        for subcat in os.listdir(organized_root):
            subcat_path = os.path.join(organized_root, subcat)
            if not os.path.isdir(subcat_path):
                continue

            # Check subfolders
            sub_items = os.listdir(subcat_path)
            for item in sub_items:
                item_path = os.path.join(subcat_path, item)
                if not os.path.isdir(item_path):
                    continue

                cat_name = f"_Organized Desktop: {subcat}"
                projects.append(inspect_project(item_path, cat_name))

    detect_duplicates(projects)
    return projects, skipped_folders

def generate_markdown_report(projects, skipped_folders):
    now = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # Group by category
    categories = {}
    for p in projects:
        cat = p["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(p)

    # State totals
    state_counts = {}
    for p in projects:
        st = p["apparent_state"].split()[0]
        state_counts[st] = state_counts.get(st, 0) + 1

    md = []
    md.append("# Complete Desktop Project Inventory & Codebase Map\n")
    md.append(f"> **Generated**: {now} | **Total Codebases & Repositories Identified**: {len(projects)}\n")
    md.append("This inventory maps every coding project, application, learning curriculum, and experiment found on the Desktop and inside `_Organized Desktop`. It distinguishes implemented functionality from documentation, catalogs languages and frameworks, notes apparent working states, and highlights relationships and duplicate repositories.\n")

    md.append("## Summary Statistics\n")
    md.append("| Metric | Count |")
    md.append("|---|---|")
    md.append(f"| **Total Identified Projects** | {len(projects)} |")
    for st, count in sorted(state_counts.items()):
        md.append(f"| Apparent State: `{st}` | {count} |")
    md.append(f"| **Categories Tracked** | {len(categories)} |\n")

    md.append("## Category Breakdown\n")
    for cat, items in sorted(categories.items()):
        md.append(f"- **{cat}**: {len(items)} projects")
    md.append("\n---\n")

    # Detailed Category Listings
    for cat, items in sorted(categories.items()):
        md.append(f"## {cat} ({len(items)} Projects)\n")
        
        for p in sorted(items, key=lambda x: x["name"].lower()):
            file_link = p["path"].replace('\\', '/')
            md.append(f"### [{p['name']}](file:///{file_link})\n")
            md.append(f"- **Path**: `{clean_rel_path(p['path'])}`")
            md.append(f"- **Purpose**: {p['purpose']}")
            md.append(f"- **Languages & Frameworks**: {', '.join(p['languages']) if p['languages'] else 'None detected'} | {', '.join(p['frameworks']) if p['frameworks'] else 'Vanilla / None'}")
            md.append(f"- **Apparent State**: `{p['apparent_state']}`")
            
            if p["features"]:
                md.append(f"- **Notable Features**: {', '.join(p['features'])}")
            
            if p["learning_material"]:
                md.append(f"- **Learning Material**: {', '.join(p['learning_material'])}")
                
            if p["related_projects"]:
                rel_strs = [f"[{r['name']}](file:///{os.path.join(DESKTOP_PATH, r['path']).replace('\\', '/')}) ({r['evidence']})" for r in p["related_projects"][:3]]
                md.append(f"- **Related / Duplicates**: {'; '.join(rel_strs)}")

            md.append("")
        md.append("---\n")

    if skipped_folders:
        md.append("## Skipped or Inaccessible Folders\n")
        for s in skipped_folders:
            md.append(f"- `{s}`")
        md.append("\n")

    return "\n".join(md)

def run():
    print("Starting desktop project discovery...")
    projects, skipped = discover_all_projects()
    print(f"Discovered {len(projects)} projects.")

    for out_dir in OUTPUT_DIRS:
        os.makedirs(out_dir, exist_ok=True)

    # 1. Write project-catalog.json
    catalog_data = {
        "metadata": {
            "generated_at": datetime.datetime.now().isoformat(),
            "desktop_root": DESKTOP_PATH,
            "total_projects": len(projects),
            "skipped_folders": skipped
        },
        "projects": projects
    }

    for out_dir in OUTPUT_DIRS:
        json_path = os.path.join(out_dir, "project-catalog.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(catalog_data, f, indent=2)
        print(f"Wrote JSON catalog to {json_path}")

    # 2. Write PROJECT_INDEX.md
    md_content = generate_markdown_report(projects, skipped)
    for out_dir in OUTPUT_DIRS:
        md_path = os.path.join(out_dir, "PROJECT_INDEX.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"Wrote Markdown index to {md_path}")

if __name__ == "__main__":
    run()
