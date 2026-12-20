module serial2parallel(input clk, rst_n, din_serial, din_valid,
                       output reg [7:0] dout_parallel, output reg dout_valid);
  reg [7:0] word;
  reg [3:0] count;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      count <= 0;
      word <= 0;
      dout_valid <= 0;
      dout_parallel <= 0;
    end else begin
      dout_valid <= (count == 8);
      if (count == 8) begin
        dout_parallel <= word;
        count <= 0;
      end else if (din_valid) begin
        word <= {word[6:0], din_serial};
        count <= count + 1;
      end
    end
  end
endmodule
