# mill-runner's firewall, opened for the machines: an address, the proxy, the model gateway, and nothing else.
/^    udp sport 67 udp dport 68 accept$/a\
    # mill's machines: DHCP, the proxy and the model gateway. The policy drops the rest.\
    iifname "ve-mill*" udp sport 68 udp dport 67 accept\
    iifname "ve-mill*" ip daddr 10.99.255.1 tcp dport { 3128, 8080 } accept
/^    udp sport 68 udp dport 67 accept$/a\
    oifname "ve-mill*" udp sport 67 udp dport 68 accept
/^  chain output {$/i\
  # Nothing is routed through this VM: not a machine to the internet, and not one machine to another.\
  chain forward {\
    type filter hook forward priority filter; policy drop;\
  }\

