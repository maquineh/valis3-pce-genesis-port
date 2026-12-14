/* The IP boot sector also uses ipx_layout.s. Allocate this only in IPX. */
.section .bss
.balign 2
.global next_module, campaign_items, campaign_clock
next_module:
.space 2
campaign_items:
.space 48
campaign_clock:
.space 2
