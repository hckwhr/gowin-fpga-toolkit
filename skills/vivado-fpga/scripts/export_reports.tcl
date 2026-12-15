# Source from an open Vivado implementation. No project or run selection.
proc fpga_export_reports {output_dir} {
    set design [current_design]
    if {$design eq ""} { error "Open an implemented design first" }
    set dir [file normalize $output_dir]
    if {[file exists $dir]} { error "Choose a new report directory" }
    file mkdir $dir
    report_timing_summary -delay_type min_max -report_unconstrained -file [file join $dir timing.rpt]
    check_timing -verbose -file [file join $dir check_timing.rpt]
    report_route_status -file [file join $dir route.rpt]
    report_clocks -file [file join $dir clocks.rpt]
    report_clock_interaction -file [file join $dir interaction.rpt]
    report_exceptions -file [file join $dir exceptions.rpt]
    report_cdc -details -file [file join $dir cdc.rpt]
    report_drc -file [file join $dir drc.rpt]
    report_methodology -file [file join $dir methodology.rpt]
    report_utilization -file [file join $dir utilization.rpt]
    report_io -file [file join $dir io.rpt]
    foreach name {timing check_timing route clocks interaction exceptions cdc drc methodology utilization io} {
        set path [file join $dir $name.rpt]
        if {![file isfile $path] || [file size $path] == 0} { error "Missing or empty report $path" }
    }
    set metadata [list [version -short] $design [get_property PART $design]]
    set receipt [open [file join $dir export.complete] {WRONLY CREAT EXCL}]
    puts $receipt $metadata
    close $receipt
    return $dir
}
