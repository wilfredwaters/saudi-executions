// The tour of "Put to Death": one step per control, in the order a reader meets them.
// Engine: tour.js (shared with DeKalb's Empty Seats). Each step sets its own scene
// through window.APP, so Back and Next work in any order.
(function(){
'use strict';

var STEPS = [
  {at:'#map', say:'Each circle is a place in Saudi Arabia where the government announced executions. Its size is how many; its slices are the crimes stated. This is the record to the end of 2016.',
    act:function(){ APP.tab('legendPane'); APP.tab('tabNow'); APP.year(2016); }},
  {at:'#play', say:'Play runs the story from 1985. Before 2004 the bars are rights groups\' yearly counts; from 2004 each person named in a government statement appears on the map.'},
  {at:'#speed', say:'Change the playback speed: 1, 2, 4 or half speed.', click:true},
  {at:'#restart', say:'Start again from 1985.'},
  {at:'#step', say:'Step by year or by month. By month, the dots arrive day by day.'},
  {at:'#caption', say:'At key moments a short caption explains what happened, with a link to its source.'},
  {at:'#chart', say:'The timeline. Executions hang down from the middle line, colored by crime; protests and appeals rise above it. Gray means counted by rights groups but missing from the government\'s records. Click a year to go there.'},
  {at:'#chartKey', say:'The key: gray bars are counted but not in the records, the white line is rights groups\' total, hollow diamonds are known death-row cases.'},
  {at:'#map', say:'Each dashed line is a protest or appeal, drawn from where it was sent to the Royal Court in Riyadh, because a royal order is the last step before every execution. Its color says who sent it: blue the UN, lime a government, violet a rights group, green a party or religious body, white a crowd. Solid means an execution; dashed means a protest. This is 2016, the year Nimr al-Nimr was executed.',
    act:function(){ APP.year(2016, true); }},
  {at:'#map', say:'By 2019, earlier years\' lines have turned gray and lost their labels, so the new year\'s stand out. Point at any line to see only those from the same sender.',
    act:function(){ APP.year(2019, true); }},
  {at:'#card', say:'How many were executed this year and since 2004, and how many protests and appeals were sent, this year and so far.',
    act:function(){ APP.tab('tabNow'); }},
  {at:'#feed', say:'Each protest and appeal as it arrives, newest first, with its source.'},
  {at:'#tools', say:'Follow keeps the camera on the story. Turn it off to move the map yourself. My location shows where you are.'},
  {at:'#nav', say:'Turn, tilt and zoom the globe. The arrow keys spin it too; Shift and the arrows turn and tilt; + and - zoom.'},
  {at:'#colorBy', say:'Color the dots and the timeline by crime, nationality, child at the time, method, place, legal basis or sex.',
    act:function(){ APP.tab('legendPane'); }},
  {at:'#key', say:'The legend is also the layer list. Switch between pies and a dot per person, tap a category to hide it, or switch the protest lines off by kind.'},
  {at:'#places', say:'The Places tab lists who protested or appealed: countries, and organizations by name. Point at one to see only its lines; click it to keep them and read everything it sent.',
    act:function(){ APP.tab('tabPlaces'); APP.year(2019, true); }},
  {at:'#saudi', say:'Below, the places in Saudi Arabia where people were executed. A red dot marks places with executions this year. Click one to fly there and read who was executed and why.'},
  {at:'#hsplit', say:'Drag this bar to share the space between the two lists.'},
  {at:'#tabDet', say:'The Details tab shows whatever you point at or click: a person, a place, or every message one sender sent. Here, everything Indonesia sent.',
    act:function(){ APP.pinOrigin('Indonesia'); }},
  {at:'.dock-tab', say:'Hide either side panel with its tab to give the map and timeline more room.',
    act:function(){ APP.reset(); }},
  {at:'#aboutBtn', say:'Where every number comes from, what is missing, and how the records were checked.'}
];

// No first-visit autostart: the intro already offers the tour.
function start(){ document.getElementById('intro').style.display = 'none'; Tour.start(STEPS, {seen:'executions-tour-seen', done:function(){ APP.reset(); }}); }
document.getElementById('tourBtn').addEventListener('click', start);
document.getElementById('introTour').addEventListener('click', start);
})();
