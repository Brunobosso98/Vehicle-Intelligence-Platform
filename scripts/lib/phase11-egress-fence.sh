#!/usr/bin/env bash

phase11_add_ipv4_egress_fence_rules() {
  local chain="$1"
  local database_ip="$2"
  shift 2
  local -a privilege=("$@")

  "${privilege[@]}" iptables -A "$chain" -o lo -j ACCEPT
  # Keep the Actions runner's already-open control connection alive. NEW
  # off-host connections still reach the final REJECT rule below.
  "${privilege[@]}" iptables -A "$chain" \
    -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  "${privilege[@]}" iptables -A "$chain" \
    -p tcp -d "$database_ip/32" --dport 5432 -j ACCEPT
  "${privilege[@]}" iptables -A "$chain" -j REJECT
  "${privilege[@]}" iptables -I OUTPUT 1 -j "$chain"
}

phase11_add_ipv6_egress_fence_rules() {
  local chain="$1"
  shift
  local -a privilege=("$@")

  "${privilege[@]}" ip6tables -A "$chain" -o lo -j ACCEPT
  # The hosted runner may use IPv6 for its already-open control connection.
  "${privilege[@]}" ip6tables -A "$chain" \
    -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  "${privilege[@]}" ip6tables -A "$chain" -j REJECT
  "${privilege[@]}" ip6tables -I OUTPUT 1 -j "$chain"
}
