// Clear at submission, never when a response arrives: a newer draft must survive.
export function takeDraft(input) {
  const question=input.value.trim();
  if(!question) throw new Error('Enter a question first.');
  if(question.length>2000) throw new Error('Keep the question under 2,000 characters.');
  input.value='';
  return question;
}
export function restoreDraft(input,question) {
  if(!input.value.trim()) input.value=question;
}
