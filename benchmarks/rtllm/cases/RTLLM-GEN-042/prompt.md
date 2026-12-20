Implement a traffic light. Cycle red 10 clocks, green 60, yellow 5, then red. Asynchronous active-low rst_n selects red with clock=10. Always assert exactly one color. On each rising clk edge if clock==1 switch to the next color with its full duration. Otherwise if green and pass_request and clock>10 set clock to 10. Else decrement clock. Never show zero. Hold outputs between edges except reset.

Use the following module interface:
module traffic_light
    (
		input rst_n, 
      input clk, 
      input pass_request,
		  output wire[7:0]clock,
      output reg red,
		  output reg yellow,
		  output reg green
    );
Return only the complete Verilog module, including the header and endmodule.
