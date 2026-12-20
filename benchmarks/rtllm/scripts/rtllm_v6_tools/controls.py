"""Положительные реализации и синтезируемые целевые дефекты двух задач."""
def positive(n,alternate=False):
    if n==17:
        if alternate:return '''module multi_booth_8bit(output reg[15:0]p,output reg rdy,input clk,reset,input[7:0]a,b);
reg[2:0]step;reg signed[7:0]ax,bx;wire signed[15:0]product=$signed(ax)*$signed(bx);
always@(posedge clk or posedge reset)if(reset)begin p<=0;rdy<=0;step<=0;ax<=0;bx<=0;end else if(!rdy)begin
if(step==0)begin ax<=a;bx<=b;end
if(step==4)begin p<=product;rdy<=1;end else step<=step+1;end endmodule'''
        return '''module multi_booth_8bit(output reg[15:0]p,output reg rdy,input clk,reset,input[7:0]a,b);
reg[2:0]phase;reg[15:0]pending;
always@(posedge clk or posedge reset)if(reset)begin phase<=0;pending<=0;p<=0;rdy<=0;end else if(!rdy)begin
if(phase==0)pending<=$signed(a)*$signed(b);
if(phase==4)begin p<=pending;rdy<=1;end else phase<=phase+1;end endmodule'''
    if n==43:
        if alternate:return '''module width_8to16(input clk,rst_n,valid_in,input[7:0]data_in,output reg valid_out,output reg[15:0]data_out);
reg[15:0]assembly;reg half,emit;
always@(posedge clk or negedge rst_n)if(!rst_n)begin assembly<=0;half<=0;emit<=0;valid_out<=0;data_out<=0;end else begin
valid_out<=emit;if(emit)data_out<=assembly;emit<=0;
if(valid_in)begin if(half)begin assembly[7:0]<=data_in;half<=0;emit<=1;end else begin assembly[15:8]<=data_in;half<=1;end end end endmodule'''
        return '''module width_8to16(input clk,rst_n,valid_in,input[7:0]data_in,output reg valid_out,output reg[15:0]data_out);
reg have_first,pending_valid;reg[7:0]first;reg[15:0]pending_word;
always@(posedge clk or negedge rst_n)if(!rst_n)begin have_first<=0;pending_valid<=0;first<=0;pending_word<=0;valid_out<=0;data_out<=0;end else begin
valid_out<=pending_valid;if(pending_valid)data_out<=pending_word;pending_valid<=0;
if(valid_in)begin if(have_first)begin pending_word<={first,data_in};pending_valid<=1;have_first<=0;end else begin first<=data_in;have_first<=1;end end end endmodule'''
    raise KeyError(n)

def mutants(n):
    s=positive(n)
    pairs={17:{'unsigned_product':('$signed(a)*$signed(b)','a*b'),
        'truncated_product':('pending<=$signed(a)*$signed(b)','pending<=($signed(a)*$signed(b)) & 16\'h00ff'),
        'live_operands':('p<=pending','p<=$signed(a)*$signed(b)'),
        'early_ready':('phase==4','phase==3'),'late_ready':('phase==4','phase==5'),
        'pulse_ready':('end else if(!rdy)begin','end else if(rdy)rdy<=0;else begin'),
        'no_product_reset':('p<=0;rdy<=0','p<=p;rdy<=0')},
43:{'swapped_bytes':('{first,data_in}','{data_in,first}'),
        'early_output':('if(have_first)begin pending_word<={first,data_in};pending_valid<=1;have_first<=0;',
            'if(have_first)begin data_out<={first,data_in};valid_out<=1;pending_valid<=0;have_first<=0;'),
        'late_output':('valid_out<=pending_valid;if(pending_valid)data_out<=pending_word;',
            'valid_out<=delay_valid;delay_valid<=pending_valid;if(delay_valid)data_out<=delay_word;delay_word<=pending_word;'),
        'counts_invalid':('if(valid_in)','if(1)'),
        'drops_on_emit':('if(valid_in)','if(valid_in && !pending_valid)'),
        'valid_stretches':('valid_out<=pending_valid','if(pending_valid)valid_out<=1'),
        'clears_output':('if(pending_valid)data_out<=pending_word;','if(pending_valid)data_out<=pending_word;else data_out<=0;'),
        'partial_survives_reset':('have_first<=0;pending_valid<=0;first<=0','have_first<=have_first;pending_valid<=0;first<=first'),
        'pending_survives_reset':('have_first<=0;pending_valid<=0;first<=0;pending_word<=0','have_first<=0;pending_valid<=pending_valid;first<=0;pending_word<=pending_word')}}
    results={}
    for name,(a,b) in pairs[n].items():
        assert a in s,(n,name);code=s.replace(a,b)
        if name=='late_output':code=code.replace('reg have_first,pending_valid;','reg delay_valid;reg[15:0]delay_word;reg have_first,pending_valid;').replace('have_first<=0;pending_valid<=0;first<=0;','delay_valid<=0;delay_word<=0;have_first<=0;pending_valid<=0;first<=0;')
        results[name]=code
    if n==17:
        results['internal_sync_reset']='''module multi_booth_8bit(output reg[15:0]p,output reg rdy,input clk,reset,input[7:0]a,b);
reg[2:0]phase;reg[15:0]pending;
always@(posedge clk)if(reset)begin phase<=0;pending<=0;end else if(!rdy)begin if(phase==0)pending<=$signed(a)*$signed(b);if(phase!=4)phase<=phase+1;end
always@(posedge clk or posedge reset)if(reset)begin p<=0;rdy<=0;end else if(!rdy && phase==4)begin p<=pending;rdy<=1;end endmodule'''
    if n==43:
        results['internal_sync_reset']='''module width_8to16(input clk,rst_n,valid_in,input[7:0]data_in,output reg valid_out,output reg[15:0]data_out);
reg have_first,pending_valid;reg[7:0]first;reg[15:0]pending_word;
always@(posedge clk)if(!rst_n)begin have_first<=0;pending_valid<=0;first<=0;pending_word<=0;end else begin pending_valid<=0;
if(valid_in)begin if(have_first)begin pending_word<={first,data_in};pending_valid<=1;have_first<=0;end else begin first<=data_in;have_first<=1;end end end
always@(posedge clk or negedge rst_n)if(!rst_n)begin valid_out<=0;data_out<=0;end else begin valid_out<=pending_valid;if(pending_valid)data_out<=pending_word;end endmodule'''
    return results
