def compose_ref_lines(*local_shas):
    return "".join(f"refs/heads/a {sha} refs/heads/a {'b' * 40}\n" for sha in local_shas)
